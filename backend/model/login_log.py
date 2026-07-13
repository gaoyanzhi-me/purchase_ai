# backend/model/login_log.py

from datetime import datetime
from typing import Optional

from sqlalchemy import String, Integer, BigInteger, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.model.base import Base
from backend.utils.time import now


class LoginLog(Base):
    """登录日志表 ORM 模型"""

    __tablename__ = "login_log"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="日志ID")
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("sys_user.id", ondelete="SET NULL"), nullable=True, comment="用户ID"
    )
    login_at: Mapped[datetime] = mapped_column(DateTime, default=now, nullable=False, comment="登录时间")
    ip_address: Mapped[str] = mapped_column(String(50), nullable=False, comment="客户端IP")
    user_agent: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="浏览器UA")
    status: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, comment="状态 1-成功 0-失败")
    fail_reason: Mapped[Optional[str]] = mapped_column(String(200), nullable=True, comment="失败原因")

    def __repr__(self) -> str:
        return f"<LoginLog(id={self.id}, user_id={self.user_id}, status={self.status})>"
