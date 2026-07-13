# backend/mcp/gateway.py

import asyncio
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.log_config import get_structlog
from backend.core.metrics import mcp_tool_requests_total, mcp_tool_duration_seconds, mcp_tool_cache_hits_total
from backend.mcp.cache import MCPCacheManager
from backend.mcp.rate_limiter import MCPRateLimiter

slog = get_structlog(__name__)


class ToolCallStatus(str, Enum):
    """Tool 调用状态"""
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CIRCUIT_OPEN = "circuit_open"
    RATE_LIMITED = "rate_limited"
    PERMISSION_DENIED = "permission_denied"
    CACHE_HIT = "cache_hit"


class MCPToolCall:
    """MCP Tool 调用请求"""
    def __init__(
        self,
        server_name: str,
        tool_name: str,
        params: Dict[str, Any],
        caller_user_id: str = "",
        caller_session_id: str = "",
        trace_id: str = "",
        skip_cache: bool = False,
    ):
        self.server_name = server_name
        self.tool_name = tool_name
        self.params = params
        self.caller_user_id = caller_user_id
        self.caller_session_id = caller_session_id
        self.trace_id = trace_id
        self.skip_cache = skip_cache


class MCPToolResponse:
    """MCP Tool 调用响应"""
    def __init__(
        self,
        server_name: str,
        tool_name: str,
        success: bool,
        status: ToolCallStatus = ToolCallStatus.FAILED,
        data: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        error_code: Optional[str] = None,
        elapsed_ms: float = 0.0,
        retry_count: int = 0,
        from_cache: bool = False,
    ):
        self.server_name = server_name
        self.tool_name = tool_name
        self.success = success
        self.status = status
        self.data = data
        self.error = error
        self.error_code = error_code
        self.elapsed_ms = elapsed_ms
        self.retry_count = retry_count
        self.from_cache = from_cache
        self.timestamp = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "server_name": self.server_name,
            "tool_name": self.tool_name,
            "success": self.success,
            "status": self.status.value,
            "data": self.data,
            "error": self.error,
            "error_code": self.error_code,
            "elapsed_ms": self.elapsed_ms,
            "retry_count": self.retry_count,
            "from_cache": self.from_cache,
            "timestamp": self.timestamp.isoformat(),
        }


class MCPGateway:
    """MCP Gateway — 统一调用入口（单例模式）"""

    _instance: Optional["MCPGateway"] = None

    def __new__(cls) -> "MCPGateway":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._registry: Dict[str, Any] = {}
            cls._instance._cache: Optional[MCPCacheManager] = None
            cls._instance._rate_limiter = MCPRateLimiter()
        return cls._instance

    def set_cache_manager(self, cache_manager: MCPCacheManager) -> None:
        """注入缓存管理器"""
        self._cache = cache_manager

    def register(self, tool: Any) -> None:
        """注册 MCP Tool"""
        self._registry[tool.full_name] = tool
        logger.debug(f"MCP Tool 注册: {tool.full_name}")

    def get_tool(self, tool_name: str) -> Optional[Any]:
        """获取已注册的 MCP Tool"""
        return self._registry.get(tool_name)

    def list_tools(self) -> List[Dict[str, Any]]:
        """列出所有已注册 Tool"""
        return [
            {
                "name": tool.full_name,
                "description": tool.description,
                "server_name": tool.server_name,
                "tool_name": tool.tool_name,
                "input_schema": tool.input_schema,
                "timeout": tool.timeout,
                "max_retries": tool.max_retries,
                "cache_ttl": tool.cache_ttl,
            }
            for tool in self._registry.values()
        ]

    async def call(self, call: MCPToolCall, db: AsyncSession = None, use_db: bool = False) -> MCPToolResponse:
        """调用 MCP Tool（完整生命周期），可选传入 DB session 或自动创建"""
        start = datetime.now()

        # 如果指定 use_db 且未传入 db，则自动创建 session
        if use_db and db is None:
            from backend.core.database import AsyncSessionLocal
            async with AsyncSessionLocal() as session:
                return await self._execute_call(call, session, start)

        return await self._execute_call(call, db, start)

    async def _execute_call(self, call: MCPToolCall, db: AsyncSession, start: datetime) -> MCPToolResponse:
        """执行 MCP Tool 调用"""

        # 1. 查找 Tool
        full_name = f"{call.server_name}.{call.tool_name}"
        tool = self._registry.get(full_name)
        if not tool:
            return MCPToolResponse(
                server_name=call.server_name,
                tool_name=call.tool_name,
                success=False,
                status=ToolCallStatus.FAILED,
                error=f"Tool 未注册: {full_name}",
                error_code="TOOL_NOT_FOUND",
            )

        # 2. 参数校验
        try:
            await tool.validate_params(call.params)
        except ValueError as e:
            return MCPToolResponse(
                server_name=call.server_name,
                tool_name=call.tool_name,
                success=False,
                status=ToolCallStatus.FAILED,
                error=str(e),
                error_code="PARAM_INVALID",
            )

        # 3. 限流检查
        if tool.should_rate_limit():
            user_id = call.caller_user_id or "anonymous"
            if not await self._rate_limiter.check(full_name, user_id):
                return MCPToolResponse(
                    server_name=call.server_name,
                    tool_name=call.tool_name,
                    success=False,
                    status=ToolCallStatus.RATE_LIMITED,
                    error="请求过于频繁，请稍后重试",
                    error_code="RATE_LIMITED",
                )

        # 4. 缓存检查
        if tool.should_cache() and self._cache and not call.skip_cache:
            cached = await self._cache.get(
                call.server_name, call.tool_name, call.params
            )
            if cached is not None:
                elapsed = (datetime.now() - start).total_seconds() * 1000
                elapsed_s = elapsed / 1000
                logger.debug(f"缓存命中: {full_name}")
                slog.info("mcp_tool_call",
                    server=call.server_name,
                    tool=call.tool_name,
                    status="cache_hit",
                    elapsed_ms=round(elapsed, 1),
                    from_cache=True,
                )
                # Prometheus 指标
                mcp_tool_requests_total.labels(server=call.server_name, tool=call.tool_name, status="cache_hit").inc()
                mcp_tool_duration_seconds.labels(server=call.server_name, tool=call.tool_name).observe(elapsed_s)
                mcp_tool_cache_hits_total.labels(server=call.server_name, tool=call.tool_name).inc()
                return MCPToolResponse(
                    server_name=call.server_name,
                    tool_name=call.tool_name,
                    success=True,
                    status=ToolCallStatus.CACHE_HIT,
                    data=cached,
                    elapsed_ms=elapsed,
                    from_cache=True,
                )

        # 5. 执行 Tool（带重试）
        try:
            result = await tool.invoke_with_retry(call.params, db=db)
            elapsed = (datetime.now() - start).total_seconds() * 1000
            elapsed_s = elapsed / 1000
            logger.info(f"MCP 调用成功: {full_name}, 耗时={elapsed:.0f}ms")
            slog.info("mcp_tool_call",
                server=call.server_name,
                tool=call.tool_name,
                status="success",
                elapsed_ms=round(elapsed, 1),
                from_cache=False,
                user_id=call.caller_user_id,
            )
            # Prometheus 指标
            mcp_tool_requests_total.labels(server=call.server_name, tool=call.tool_name, status="success").inc()
            mcp_tool_duration_seconds.labels(server=call.server_name, tool=call.tool_name).observe(elapsed_s)

            # 6. 写入缓存
            if tool.should_cache() and self._cache:
                await self._cache.set(
                    call.server_name, call.tool_name, call.params,
                    result, tool.cache_ttl,
                )

            return MCPToolResponse(
                server_name=call.server_name,
                tool_name=call.tool_name,
                success=True,
                status=ToolCallStatus.SUCCESS,
                data=result,
                elapsed_ms=elapsed,
            )
        except Exception as e:
            elapsed = (datetime.now() - start).total_seconds() * 1000
            elapsed_s = elapsed / 1000
            logger.error(f"MCP 调用失败: {full_name}, error={e}")
            slog.error("mcp_tool_call",
                server=call.server_name,
                tool=call.tool_name,
                status="error",
                elapsed_ms=round(elapsed, 1),
                error=str(e),
                user_id=call.caller_user_id,
            )
            # Prometheus 指标
            mcp_tool_requests_total.labels(server=call.server_name, tool=call.tool_name, status="error").inc()
            mcp_tool_duration_seconds.labels(server=call.server_name, tool=call.tool_name).observe(elapsed_s)
            return MCPToolResponse(
                server_name=call.server_name,
                tool_name=call.tool_name,
                success=False,
                status=ToolCallStatus.FAILED,
                error=str(e),
                elapsed_ms=elapsed,
            )

    async def batch_call(
        self, calls: List[MCPToolCall], db: AsyncSession = None, use_db: bool = False,
    ) -> List[MCPToolResponse]:
        """并行批量调用 MCP Tool

        Args:
            use_db: True 时为每个调用创建独立 DB session（支持并发），
                    False 时使用 mock 数据
        """
        if use_db:
            from backend.core.database import AsyncSessionLocal

            async def _call_with_session(call: MCPToolCall) -> MCPToolResponse:
                async with AsyncSessionLocal() as session:
                    return await self.call(call, db=session)

            tasks = [_call_with_session(c) for c in calls]
            return await asyncio.gather(*tasks)
        else:
            tasks = [self.call(c, db=db) for c in calls]
            return await asyncio.gather(*tasks)


# 全局单例
mcp_gateway = MCPGateway()
