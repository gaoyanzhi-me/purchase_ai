# backend/graph/state/__init__.py

from typing import TypedDict, List, Annotated, Dict, Any

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class MainGraphState(TypedDict):
    """Main Graph 全局 State"""
    # 会话标识
    session_id: str
    user_id: str
    tenant_id: str

    # 消息历史
    messages: Annotated[List[BaseMessage], add_messages]

    # 意图路由
    intent: str
    intent_confidence: float

    # 流式输出
    stream_buffer: List[str]
    stream_output: str

    # Checkpoint
    checkpoint_ref: str  # 重命名避免与 LangGraph 保留 channel 冲突
    last_node: str

    # Memory
    memory_context: List[Dict[str, Any]]

    # 错误
    error_code: str
    error_message: str

    # 业务上下文
    business_context: Dict[str, Any]
    mcp_results: List[Dict[str, Any]]

    # 重试
    retry_count: int
    max_retries: int

    # 节点执行
    current_node: str
    node_results: Dict[str, Any]


class SubGraphBaseState(TypedDict):
    """Sub Graph 基础 State"""
    session_id: str
    user_id: str
    tenant_id: str
    messages: Annotated[List[BaseMessage], add_messages]

    business_context: Dict[str, Any]
    mcp_results: List[Dict[str, Any]]

    stream_buffer: List[str]
    stream_output: str

    current_node: str
    node_results: Dict[str, Any]

    retry_count: int
    max_retries: int

    error_code: str
    error_message: str
