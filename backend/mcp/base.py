# backend/mcp/base.py

from functools import wraps
from typing import Dict, Any, Optional
from loguru import logger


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
    input_schema: Dict[str, Any] = {}
    output_schema: Dict[str, Any] = {}
    timeout: int = 30
    max_retries: int = 3
    retry_backoff_base: float = 1.0
    retry_backoff_multiplier: float = 2.0
    cache_ttl: int = 0
    required_permissions: list[str] = []
    rate_limit: int = 0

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
            if schema.get("type") == "string" and not isinstance(value, str):
                raise ValueError(f"参数 {field} 类型错误，期望 string")
            if schema.get("type") == "integer" and not isinstance(value, int):
                raise ValueError(f"参数 {field} 类型错误，期望 integer")
            if schema.get("type") == "number" and not isinstance(value, (int, float)):
                raise ValueError(f"参数 {field} 类型错误，期望 number")


def register_mcp_tool(cls):
    """MCP Tool 注册装饰器"""
    instance = cls()
    from backend.mcp.gateway import MCPGateway
    gateway = MCPGateway()
    gateway.register(instance)
    logger.info(f"MCP Tool 已注册: {instance.full_name}")
    return cls
