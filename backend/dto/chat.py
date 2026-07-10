# backend/dto/chat.py

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """对话请求"""
    message: str = Field(..., min_length=1, max_length=10000, description="用户消息")
    session_id: str = Field(default="", description="会话 ID，为空则新建会话")


class ChatHistoryRequest(BaseModel):
    """对话历史请求"""
    session_id: str = Field(..., description="会话 ID")
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=100, description="每页条数")


class SSEEvent(BaseModel):
    """SSE 事件"""
    event: str = Field(description="事件类型")
    data: dict = Field(description="事件数据")
