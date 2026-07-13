# backend/model/base.py

from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from backend.utils.time import now


class Base(DeclarativeBase):
    """SQLAlchemy 2.x 声明式基类"""
    pass


class TimestampMixin:
    """创建时间和更新时间混入（统一使用北京时间）"""
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=now,
        nullable=False,
        comment="创建时间",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=now,
        onupdate=now,
        nullable=False,
        comment="更新时间",
    )
