# backend/model/session.py
"""
会话 (Session) ORM 模型

对应设计文档 Phase 03 P03-T08：Session CRUD API
用于前端会话管理（新建/切换/删除/历史消息）
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import String, Integer, DateTime, Text, Boolean, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.model.base import Base, TimestampMixin


class ChatSession(Base, TimestampMixin):
    """聊天会话表"""

    __tablename__ = "chat_session"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="会话ID")
    session_id: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True, comment="会话唯一标识（UUID）"
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("sys_user.id"), nullable=False, index=True, comment="所属用户ID"
    )
    title: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="会话标题（默认取自首条消息截断）"
    )
    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False, comment="状态: active/archived"
    )
    message_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="消息数量"
    )
    last_message: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="最后一条消息摘要"
    )
    last_message_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="最后消息时间"
    )
    is_deleted: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="软删除"
    )
    requirement_state: Mapped[Optional[dict]] = mapped_column(
        JSON, nullable=True, comment="需求分析状态快照"
    )
    category: Mapped[str] = mapped_column(
        String(20), default="chat", nullable=False, index=True,
        comment="会话分类: chat/requirement/supplier/match"
    )

    def __repr__(self) -> str:
        return f"<ChatSession(id={self.id}, session_id='{self.session_id}', title='{self.title}')>"
