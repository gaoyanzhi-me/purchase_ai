# backend/dto/chat_message.py
"""消息相关 DTO"""

from datetime import datetime
from typing import Optional, Dict, Any, List

from pydantic import BaseModel, Field


class MessageSaveRequest(BaseModel):
    """保存/更新消息请求"""
    session_id: str = Field(default="", description="会话ID")
    role: str = Field(default="", description="角色: user/assistant/system/tool")
    content: str = Field(default="", description="消息文本内容")
    result_data: Optional[Dict[str, Any]] = Field(
        default=None, description="结构化结果数据"
    )


class MessageItem(BaseModel):
    """消息列表项"""
    id: str
    session_id: str
    role: str
    content: str
    result_data: Optional[Dict[str, Any]] = None
    created_at: str


class MessageListResponse(BaseModel):
    """消息列表响应"""
    items: List[MessageItem]
    total: int
    page: int = 1
    page_size: int = 50
