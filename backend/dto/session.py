# backend/dto/session.py
"""会话相关 DTO"""

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field


class SessionCreateRequest(BaseModel):
    """创建会话请求"""
    title: Optional[str] = Field(default=None, max_length=200, description="会话标题")
    category: str = Field(default="chat", description="会话分类: chat/requirement/supplier/match")


class SessionCreateResponse(BaseModel):
    """创建会话响应"""
    session_id: str
    title: Optional[str] = None
    category: str = "chat"
    created_at: datetime


class SessionItem(BaseModel):
    """会话列表项"""
    session_id: str
    title: Optional[str] = None
    category: str = "chat"
    status: str
    message_count: int
    last_message: Optional[str] = None
    last_message_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    requirement_state: Optional[dict] = None


class SessionListResponse(BaseModel):
    """会话列表响应"""
    items: List[SessionItem]
    total: int
    page: int = 1
    page_size: int = 50


class SessionDeleteResponse(BaseModel):
    """删除会话响应"""
    session_id: str
    deleted: bool
