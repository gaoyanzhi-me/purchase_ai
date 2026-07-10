# backend/dto/mcp.py

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class MCPToolInfo(BaseModel):
    """MCP Tool 信息"""
    name: str = Field(description="Tool 完整名称")
    description: str = Field(description="Tool 描述")
    server_name: str = Field(description="所属 MCP Server")
    tool_name: str = Field(description="Tool 名称（不含前缀）")
    input_schema: Dict[str, Any] = Field(description="输入参数 JSON Schema")
    timeout: int = Field(description="超时时间（秒）")
    max_retries: int = Field(description="最大重试次数")
    cache_ttl: int = Field(description="缓存 TTL（秒）")


class MCPToolCallRequest(BaseModel):
    """MCP Tool 调用请求"""
    tool_name: str = Field(description="Tool 完整名称")
    params: Dict[str, Any] = Field(description="调用参数")
    skip_cache: bool = Field(default=False, description="是否跳过缓存")


class MCPToolResponse(BaseModel):
    """MCP Tool 调用响应"""
    success: bool = Field(description="是否成功")
    status: str = Field(description="调用状态")
    data: Optional[Dict[str, Any]] = Field(default=None, description="返回数据")
    error: Optional[str] = Field(default=None, description="错误信息")
    error_code: Optional[str] = Field(default=None, description="错误码")
    elapsed_ms: float = Field(description="耗时（毫秒）")
    retry_count: int = Field(default=0, description="重试次数")
    from_cache: bool = Field(default=False, description="是否来自缓存")
    timestamp: datetime = Field(description="响应时间戳")
