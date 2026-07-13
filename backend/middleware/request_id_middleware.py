# backend/middleware/request_id_middleware.py
"""
Request ID 中间件 + 幂等设计（Redis 分布式锁）

功能：
1. 每个请求生成/透传 X-Request-Id（UUID7 时间排序）
2. 注入 request.state.request_id，供全链路使用
3. 响应头自动携带 X-Request-Id
4. 日志自动关联 request_id
5. 幂等保护：对 POST/PUT/DELETE 请求，同一 request_id 在 TTL 内不重复处理

幂等设计要点：
- 客户端可通过 X-Request-Id 或 X-Idempotency-Key 主动传入幂等键
- 服务端生成时使用 UUID7（含时间戳），天然有序
- 使用 Redis SETNX 实现分布式锁，原子抢占处理权，消除并发竞态
- 同一 key 先存 "processing"（锁）→ 处理完成后覆盖为 JSON 结果数据
- 并发请求检测到锁后会轮询等待结果（最多 5 秒），超时返回 409
- 锁 TTL 10 秒防死锁：持有人崩溃后自动释放，后续请求可重新抢占

依赖：
- settings.IDEMPOTENT_ENABLED: 是否开启幂等（默认 True）
- settings.IDEMPOTENT_TTL: 结果缓存 TTL（秒，默认 300）
- Redis 连接可用时生效，Redis 不可用时降级为普通模式（不影响可用性）

Redis 分布式锁原理：
  SET key "processing" NX EX lock_ttl
  - NX → 仅 key 不存在时设置（原子抢占）
  - EX → 设置过期时间（防死锁）
  - 返回 True → 获得锁，执行业务
  - 返回 None → 锁被占用，轮询等待结果
"""

import asyncio
import json
import time
import uuid
from typing import Optional

import structlog
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse

from backend.settings import settings


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Request ID + 幂等中间件"""

    IDEMPOTENT_HEADER = "X-Idempotency-Key"
    IDEMPOTENT_RESPONSE_HEADER = "X-Idempotent"
    REQUEST_ID_HEADER = "X-Request-Id"
    IDEMPOTENT_REDIS_PREFIX = "idempotent:"
    IDEMPOTENT_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

    # 分布式锁参数
    LOCK_TTL = 10         # 处理锁 TTL（秒，防死锁）
    MAX_WAIT = 5          # 最大等待结果时间（秒）
    POLL_INTERVAL = 0.2   # 轮询间隔（秒）

    async def dispatch(self, request: Request, call_next):
        # 1. 获取或生成 Request ID
        request_id = self._get_or_generate_request_id(request)
        request.state.request_id = request_id

        # 2. 日志关联（Loguru + structlog）
        with logger.contextualize(request_id=request_id):
            # 将 request_id 绑定到 structlog 上下文，供所有 structlog 日志自动携带
            structlog.contextvars.clear_contextvars()
            structlog.contextvars.bind_contextvars(request_id=request_id)

            logger.debug(
                f"{request.method} {request.url.path} "
                f"client={request.client.host if request.client else 'unknown'}"
            )

            # 3. 幂等保护（仅写操作）
            if self._should_check_idempotency(request.method):
                idempotent_response = await self._handle_idempotent(request_id, request, call_next)
                if idempotent_response is not None:
                    return idempotent_response

            # 4. 正常处理请求（非写操作，或幂等降级）
            response = await call_next(request)

            # 5. 响应头注入 Request ID
            response.headers[self.REQUEST_ID_HEADER] = request_id

            return response

    # ── 分布式锁幂等核心 ────────────────────────────────────────

    async def _handle_idempotent(
        self, request_id: str, request: Request, call_next,
    ) -> Optional[Response]:
        """基于 Redis SETNX 的幂等处理

        返回 None 表示降级（Redis 不可用），走正常流程。
        """
        try:
            from backend.core.redis import get_redis
            r = await get_redis()
        except Exception:
            logger.warning("Redis 不可用，幂等降级放行")
            return None

        key = f"{self.IDEMPOTENT_REDIS_PREFIX}{request_id}"

        # Step A: 原子抢占处理锁
        acquired = await self._try_acquire_lock(r, key)
        if acquired is None:
            # Redis 操作失败，降级放行
            return None

        if acquired:
            # ✅ 抢到锁 → 处理请求 → 写结果
            return await self._process_and_cache(r, key, request, call_next)
        else:
            # ❌ 未抢到 → 轮询等待结果
            return await self._wait_for_result(r, key, request_id)

    async def _try_acquire_lock(self, redis_client, key: str) -> Optional[bool]:
        """尝试获取分布式锁（SETNX）

        Returns:
            True  — 获取锁成功（首次请求）
            False — 锁已被占用（并发请求）
            None  — Redis 操作异常（降级放行）
        """
        try:
            # SET key "processing" NX EX lock_ttl
            result = await redis_client.set(key, "processing", nx=True, ex=self.LOCK_TTL)
            if result:
                logger.debug(f"幂等锁获取成功: {key}")
            else:
                logger.debug(f"幂等锁已被占用，等待结果: {key}")
            return result is not None
        except Exception as e:
            logger.warning(f"幂等锁获取失败（降级放行）: {e}")
            return None

    async def _process_and_cache(
        self, redis_client, key: str, request: Request, call_next,
    ) -> Response:
        """处理请求并将结果写入 Redis"""
        try:
            response = await call_next(request)

            # 仅成功响应缓存（4xx/5xx 不缓存，让客户端可重试）
            if 200 <= response.status_code < 300:
                await self._write_result(redis_client, key, response)
            else:
                # 失败响应删除锁，允许重试
                await redis_client.delete(key)
                logger.debug(f"非成功响应 ({response.status_code})，幂等锁已释放")

        except Exception:
            # 处理异常也要释放锁
            try:
                await redis_client.delete(key)
            except Exception:
                pass
            raise

        response.headers[self.REQUEST_ID_HEADER] = request.state.request_id
        return response

    async def _write_result(self, redis_client, key: str, response: Response) -> None:
        """将处理结果写入 Redis（覆盖锁标记）"""
        try:
            body = None
            if hasattr(response, "body"):
                body = response.body
            elif hasattr(response, "raw_headers"):
                # StreamingResponse 不适合缓存
                logger.debug(f"响应类型不支持幂等缓存: {type(response).__name__}")
                return

            if body is None:
                return

            ttl = getattr(settings, "idempotent_ttl", 300)
            cache_data = {
                "status_code": response.status_code,
                "body": body.decode("utf-8") if isinstance(body, bytes) else body,
                "headers": dict(response.headers),
            }

            await redis_client.setex(key, ttl, json.dumps(cache_data, ensure_ascii=False))
            logger.debug(f"幂等结果已缓存: {key}, ttl={ttl}s")
        except Exception as e:
            logger.warning(f"幂等缓存写入失败（降级放行）: {e}")

    async def _wait_for_result(
        self, redis_client, key: str, request_id: str,
    ) -> Response:
        """轮询等待处理结果（被并发请求阻塞时调用）"""
        elapsed = 0.0
        while elapsed < self.MAX_WAIT:
            await asyncio.sleep(self.POLL_INTERVAL)
            elapsed += self.POLL_INTERVAL

            try:
                val = await redis_client.get(key)
            except Exception:
                continue

            if val is None:
                # 锁已过期且无结果 → 尝试重新抢占
                logger.warning(f"幂等锁超时未出结果，尝试重新抢占: {request_id}")
                re_acquired = await self._try_acquire_lock(redis_client, key)
                if re_acquired:
                    # 重试成功，但这里无法再处理请求（call_next 不可重入）
                    # 返回 503 让客户端重试
                    return JSONResponse(
                        content={"code": 9001, "message": "服务暂时不可用，请重试"},
                        status_code=503,
                        headers={self.REQUEST_ID_HEADER: request_id},
                    )
                # 重新抢占失败，继续等
                continue

            if val == "processing":
                # 仍在处理中，继续等待
                continue

            # 拿到结果了
            try:
                cached = json.loads(val)
                logger.info(f"幂等命中（等待 {elapsed:.1f}s）: {request_id}")
                response = JSONResponse(
                    content=cached["body"],
                    status_code=cached["status_code"],
                )
                response.headers[self.IDEMPOTENT_RESPONSE_HEADER] = "hit"
                response.headers[self.REQUEST_ID_HEADER] = request_id
                return response
            except (json.JSONDecodeError, KeyError):
                logger.warning(f"幂等缓存数据损坏: {request_id}")
                # 清理损坏数据，返回冲突
                try:
                    await redis_client.delete(key)
                except Exception:
                    pass
                break

        # 超时：返回 409 Conflict
        logger.warning(f"幂等等待超时 ({self.MAX_WAIT}s): {request_id}")
        return JSONResponse(
            content={"code": 9002, "message": "请求处理中，请稍后重试"},
            status_code=409,
            headers={self.REQUEST_ID_HEADER: request_id},
        )

    # ── 辅助方法 ───────────────────────────────────────────────

    def _get_or_generate_request_id(self, request: Request) -> str:
        """从请求头提取或生成新 Request ID（UUID7 格式）"""
        idempotent_key = request.headers.get(self.IDEMPOTENT_HEADER)
        if idempotent_key:
            return idempotent_key

        request_id = request.headers.get(self.REQUEST_ID_HEADER)
        if request_id:
            return request_id

        return self._generate_uuid7()

    def _should_check_idempotency(self, method: str) -> bool:
        """是否需要对当前请求做幂等检查"""
        return (
            getattr(settings, "idempotent_enabled", True)
            and method.upper() in self.IDEMPOTENT_METHODS
        )

    @staticmethod
    def _generate_uuid7() -> str:
        """生成 UUID7（前 48 位为毫秒时间戳，天然按时间排序）"""
        ts = int(time.time() * 1000)
        rand = uuid.uuid4().int
        uuid7 = uuid.UUID(fields=(
            ts & 0xFFFFFFFF,
            (ts >> 32) & 0xFFFF,
            0x7000 | ((ts >> 48) & 0x0FFF),
            0x80 | ((rand >> 56) & 0x3F),
            (rand >> 48) & 0xFF,
            rand & 0xFFFFFFFFFFFF,
        ))
        return str(uuid7)


def get_request_id(request: Request) -> str:
    """从请求中提取 request_id（供依赖注入使用）"""
    return getattr(request.state, "request_id", "unknown")
