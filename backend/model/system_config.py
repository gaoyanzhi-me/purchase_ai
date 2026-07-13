# backend/model/system_config.py
"""系统配置 ORM 模型"""

from datetime import datetime
from typing import Optional

from sqlalchemy import String, Integer, BigInteger, DateTime, Boolean, Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from backend.model.base import Base
from backend.utils.time import now


class SystemConfig(Base):
    """系统配置表 — 键值对存储"""
    __tablename__ = "system_config"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="配置ID")
    config_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, comment="配置键")
    config_value: Mapped[str] = mapped_column(Text, nullable=False, comment="配置值")
    config_type: Mapped[str] = mapped_column(String(32), nullable=False, default="string", comment="值类型: string/int/float/bool/json")
    description: Mapped[Optional[str]] = mapped_column(String(256), comment="配置说明")
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, comment="是否公开（false=涉及密钥）")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, default=1, comment="租户ID")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now, onupdate=now, comment="更新时间")

    __table_args__ = (
        Index("idx_sc_key", "config_key"),
        Index("idx_sc_tenant_id", "tenant_id"),
        {"comment": "系统配置表"},
    )

    def __repr__(self) -> str:
        return f"<SystemConfig(key='{self.config_key}', value='{self.config_value[:30]}...')>"
