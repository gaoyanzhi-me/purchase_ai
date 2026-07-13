# backend/model/conversation_memory.py

from datetime import datetime
from typing import Optional

from sqlalchemy import String, Integer, Text, DateTime, BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from backend.model.base import Base
from backend.utils.time import now


class ConversationMemory(Base):
    """对话记忆表 — 支持 FULLTEXT ngram 检索"""

    __tablename__ = "conversation_memory"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="记忆ID")
    session_id: Mapped[str] = mapped_column(String(64), nullable=False, comment="会话ID")
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, comment="用户ID")
    summary: Mapped[str] = mapped_column(Text, nullable=False, comment="对话摘要")
    keywords: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="关键词（逗号分隔）")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, nullable=False, comment="创建时间")

    def __repr__(self) -> str:
        return f"<ConversationMemory(id={self.id}, session_id='{self.session_id}')>"
