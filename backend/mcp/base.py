# backend/mcp/base.py

from typing import Dict, Any, Optional
from loguru import logger

from backend.mcp.retry import retry_with_backoff


class BaseMCPTool:
    """MCP Tool 基类"""

    server_name: str = ""
    """MCP Server 名称"""

    tool_name: str = ""
    """Tool 名称（不含前缀）"""

    @property
    def full_name(self) -> str:
        """完整名称: erp.get_purchase_order"""
        return f"{self.server_name}.{self.tool_name}"

    description: str = ""
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    timeout: int = 30
    max_retries: int = 3
    retry_backoff_base: float = 1.0
    retry_backoff_multiplier: float = 2.0
    cache_ttl: int = 0
    required_permissions: list[str]
    rate_limit: int = 0

    def __init__(self) -> None:
        """初始化，为可变类型提供实例级默认值（仅在子类未覆盖时）"""
        cls = type(self)
        if "input_schema" not in cls.__dict__:
            self.input_schema = {}
        if "output_schema" not in cls.__dict__:
            self.output_schema = {}
        if "required_permissions" not in cls.__dict__:
            self.required_permissions = []

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        """执行 Tool 逻辑（子类必须实现）"""
        raise NotImplementedError("Subclass must implement execute()")

    async def validate_params(self, params: Dict[str, Any]) -> None:
        """参数校验"""
        required = self.input_schema.get("required", [])
        properties = self.input_schema.get("properties", {})

        for field in required:
            if field not in params:
                raise ValueError(f"缺少必填参数: {field}")

        for field, value in params.items():
            schema = properties.get(field, {})
            schema_type = schema.get("type", "")
            if schema_type == "string" and not isinstance(value, str):
                raise ValueError(f"参数 {field} 类型错误，期望 string")
            if schema_type == "integer" and not isinstance(value, int):
                raise ValueError(f"参数 {field} 类型错误，期望 integer")
            if schema_type == "number" and not isinstance(value, (int, float)):
                raise ValueError(f"参数 {field} 类型错误，期望 number")
            if schema_type == "boolean" and not isinstance(value, bool):
                raise ValueError(f"参数 {field} 类型错误，期望 boolean")
            if schema_type == "array" and not isinstance(value, list):
                raise ValueError(f"参数 {field} 类型错误，期望 array")
            if schema_type == "object" and not isinstance(value, dict):
                raise ValueError(f"参数 {field} 类型错误，期望 object")

    async def invoke_with_retry(
        self, params: Dict[str, Any], db=None
    ) -> Dict[str, Any]:
        """带指数退避重试的调用包装"""
        if self.max_retries <= 0:
            return await self.execute(params, db=db)

        return await retry_with_backoff(
            self.execute,
            params,
            db=db,
            max_retries=self.max_retries,
            backoff_base=self.retry_backoff_base,
            backoff_multiplier=self.retry_backoff_multiplier,
        )

    def should_cache(self) -> bool:
        """是否需要缓存（cache_ttl > 0 表示启用缓存）"""
        return self.cache_ttl > 0

    def should_rate_limit(self) -> bool:
        """是否需要限流（rate_limit > 0 表示启用限流）"""
        return self.rate_limit > 0


def register_mcp_tool(cls):
    """MCP Tool 注册装饰器"""
    instance = cls()
    from backend.mcp.gateway import MCPGateway
    gateway = MCPGateway()
    gateway.register(instance)
    logger.info(f"MCP Tool 已注册: {instance.full_name}")
    return cls
