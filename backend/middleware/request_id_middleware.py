# backend/middleware/request_id_middleware.py
"""
Request ID 中间件 + 幂等设计

功能：
1. 每个请求生成/透传 X-Request-Id（UUID7 时间排序）
2. 注入 request.state.request_id，供全链路使用
3. 响应头自动携带 X-Request-Id
4. 日志自动关联 request_id
5. 幂等保护：对 POST/PUT/DELETE 请求，同一 request_id 在 TTL 内不重复处理

幂等设计要点：
- 客户端可通过 X-Request-Id 或 X-Idempotency-Key 主动传入幂等键
- 服务端生成时使用 UUID7（含时间戳），天然有序
- Redis 缓存幂等结果（key: idempotent:{request_id}，TTL 可配）
- 缓存命中时返回 200 + X-Idempotent: hit 响应头
- 仅对写操作（POST/PUT/PATCH/DELETE）启用幂等保护，GET 请求跳过

依赖：
- settings.IDEMPOTENT_ENABLED: 是否开启幂等（默认 True）
- settings.IDEMPOTENT_TTL: Redis 缓存 TTL（秒，默认 300）
- Redis 连接可用时生效，Redis 不可用时降级为普通模式（不影响可用性）
"""

import json
import time
import uuid
from typing import Optional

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

    async def dispatch(self, request: Request, call_next):
        # 1. 获取或生成 Request ID
        request_id = self._get_or_generate_request_id(request)
        request.state.request_id = request_id

        # 2. 日志关联
        with logger.contextualize(request_id=request_id):
            logger.debug(
                f"{request.method} {request.url.path} "
                f"client={request.client.host if request.client else 'unknown'}"
            )

            # 3. 幂等检查（仅写操作）
            if self._should_check_idempotency(request.method):
                cached_response = await self._check_idempotent_cache(request_id)
                if cached_response is not None:
                    logger.info(f"幂等命中: {request_id}")
                    response = JSONResponse(
                        content=cached_response["body"],
                        status_code=cached_response["status_code"],
                    )
                    response.headers[self.IDEMPOTENT_RESPONSE_HEADER] = "hit"
                    response.headers[self.REQUEST_ID_HEADER] = request_id
                    return response

            # 4. 正常处理请求
            response = await call_next(request)

            # 5. 幂等结果缓存（仅成功的写操作）
            if self._should_check_idempotency(request.method) and 200 <= response.status_code < 300:
                await self._cache_idempotent_result(request_id, response)

            # 6. 响应头注入 Request ID
            response.headers[self.REQUEST_ID_HEADER] = request_id

            return response

    def _get_or_generate_request_id(self, request: Request) -> str:
        """从请求头提取或生成新 Request ID（UUID7 格式）"""
        # 优先使用幂等键
        idempotent_key = request.headers.get(self.IDEMPOTENT_HEADER)
        if idempotent_key:
            return idempotent_key

        # 其次使用请求携带的 Request ID
        request_id = request.headers.get(self.REQUEST_ID_HEADER)
        if request_id:
            return request_id

        # 自动生成 UUID7（时间排序）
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
        # UUID fields: time_low(32), time_mid(16), time_hi_and_version(16),
        #              clock_seq_hi_and_reserved(8), clock_seq_low(8), node(48)
        uuid7 = uuid.UUID(fields=(
            ts & 0xFFFFFFFF,                    # time_low
            (ts >> 32) & 0xFFFF,                # time_mid
            0x7000 | ((ts >> 48) & 0x0FFF),     # ver=7 + time_hi
            0x80 | ((rand >> 56) & 0x3F),       # var=10 + clock_seq_hi
            (rand >> 48) & 0xFF,                # clock_seq_low
            rand & 0xFFFFFFFFFFFF,              # node
        ))
        return str(uuid7)

    async def _check_idempotent_cache(self, request_id: str) -> Optional[dict]:
        """检查 Redis 中是否存在幂等缓存"""
        try:
            from backend.core.redis import redis_client
            key = f"{self.IDEMPOTENT_REDIS_PREFIX}{request_id}"
            data = await redis_client.get(key)
            if data:
                return json.loads(data)
        except Exception as e:
            logger.warning(f"幂等缓存检查失败（降级放行）: {e}")
        return None

    async def _cache_idempotent_result(
        self, request_id: str, response: Response
    ) -> None:
        """缓存幂等结果到 Redis"""
        try:
            from backend.core.redis import redis_client
            ttl = getattr(settings, "idempotent_ttl", 300)

            # 读取响应体（需要缓存的话需要先读取）
            body = None
            if hasattr(response, "body"):
                body = response.body
            elif hasattr(response, "raw_headers"):
                # StreamingResponse 等不适合缓存
                logger.debug(f"响应类型不支持幂等缓存: {type(response).__name__}")
                return

            if body is None:
                return

            cache_data = {
                "status_code": response.status_code,
                "body": body.decode("utf-8") if isinstance(body, bytes) else body,
                "headers": dict(response.headers),
            }

            key = f"{self.IDEMPOTENT_REDIS_PREFIX}{request_id}"
            await redis_client.setex(key, ttl, json.dumps(cache_data, ensure_ascii=False))
            logger.debug(f"幂等结果已缓存: {request_id}, ttl={ttl}s")
        except Exception as e:
            logger.warning(f"幂等缓存写入失败（降级放行）: {e}")


# 快捷函数：从 request.state 提取 request_id
def get_request_id(request: Request) -> str:
    """从请求中提取 request_id（供依赖注入使用）"""
    return getattr(request.state, "request_id", "unknown")
