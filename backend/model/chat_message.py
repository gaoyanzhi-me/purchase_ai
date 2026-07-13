# backend/model/chat_message.py
"""
单条消息 (ChatMessage) ORM 模型

用于持久化存储对话中的每一条消息（用户/AI/系统/工具）。
支持结构化结果数据（需求报告/供应商评估报告/匹配报告等）。
"""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, Text, DateTime, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.model.base import Base
from backend.utils.time import now


def _generate_uuid() -> str:
    return uuid.uuid4().hex


class ChatMessage(Base):
    """聊天消息表"""

    __tablename__ = "chat_message"

    id: Mapped[str] = mapped_column(
        String(32), primary_key=True, default=_generate_uuid, comment="消息ID（UUID）"
    )
    session_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("chat_session.session_id"),
        nullable=False, index=True, comment="所属会话ID"
    )
    role: Mapped[str] = mapped_column(
        String(20), nullable=False,
        comment="角色: user/assistant/system/tool"
    )
    content: Mapped[str] = mapped_column(
        Text, nullable=False, comment="消息文本内容"
    )
    result_data: Mapped[Optional[dict]] = mapped_column(
        JSON, nullable=True,
        comment="结构化结果数据（需求报告/供应商评估/匹配报告等）"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=now, nullable=False, comment="创建时间"
    )

    def __repr__(self) -> str:
        return f"<ChatMessage(id={self.id}, session_id='{self.session_id}', role='{self.role}')>"
