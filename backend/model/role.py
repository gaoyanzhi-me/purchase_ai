# backend/model/role.py
"""角色 ORM 模型"""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, BigInteger, DateTime, Boolean, Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from backend.model.base import Base


class Role(Base):
    """角色表"""
    __tablename__ = "sys_role"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="角色ID")
    role_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, comment="角色编码")
    role_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="角色名称")
    description: Mapped[Optional[str]] = mapped_column(String(256), comment="角色描述")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, comment="启用状态")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, default=1, comment="租户ID")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    __table_args__ = (
        Index("idx_role_code", "role_code"),
        Index("idx_role_tenant_id", "tenant_id"),
        {"comment": "角色表"},
    )

    def __repr__(self) -> str:
        return f"<Role(id={self.id}, code='{self.role_code}')>"


class UserRole(Base):
    """用户角色关联表"""
    __tablename__ = "sys_user_role"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="关联ID")
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, comment="用户ID")
    role_id: Mapped[int] = mapped_column(Integer, nullable=False, comment="角色ID")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, comment="创建时间")

    __table_args__ = (
        Index("idx_ur_user_id", "user_id"),
        Index("idx_ur_role_id", "role_id"),
        Index("idx_ur_user_role", "user_id", "role_id", unique=True),
        {"comment": "用户角色关联表"},
    )

    def __repr__(self) -> str:
        return f"<UserRole(user_id={self.user_id}, role_id={self.role_id})>"
