# backend/model/permission.py
"""权限 ORM 模型"""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, DateTime, Boolean, BigInteger, Index
from sqlalchemy.orm import Mapped, mapped_column

from backend.model.base import Base


class Permission(Base):
    """权限表 — 自引用树形（menu → button → api）"""
    __tablename__ = "sys_permission"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="权限ID")
    parent_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, default=None, comment="父权限ID（树形结构）")
    permission_code: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, comment="权限编码，如 purchase:order:create")
    permission_name: Mapped[str] = mapped_column(String(128), nullable=False, comment="权限名称")
    permission_type: Mapped[str] = mapped_column(String(32), nullable=False, comment="类型: menu/button/api")
    resource_path: Mapped[Optional[str]] = mapped_column(String(256), comment="资源路径（API路径或前端路由）")
    icon: Mapped[Optional[str]] = mapped_column(String(64), comment="菜单图标")
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="排序号")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, comment="启用状态")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    __table_args__ = (
        Index("idx_perm_code", "permission_code"),
        Index("idx_perm_parent_id", "parent_id"),
        Index("idx_perm_type", "permission_type"),
        {"comment": "权限表"},
    )

    def __repr__(self) -> str:
        return f"<Permission(id={self.id}, code='{self.permission_code}')>"


class RolePermission(Base):
    """角色权限关联表"""
    __tablename__ = "sys_role_permission"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="关联ID")
    role_id: Mapped[int] = mapped_column(Integer, nullable=False, comment="角色ID")
    permission_id: Mapped[int] = mapped_column(Integer, nullable=False, comment="权限ID")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, comment="创建时间")

    __table_args__ = (
        Index("idx_rp_role_id", "role_id"),
        Index("idx_rp_permission_id", "permission_id"),
        Index("idx_rp_role_permission", "role_id", "permission_id", unique=True),
        {"comment": "角色权限关联表"},
    )

    def __repr__(self) -> str:
        return f"<RolePermission(role_id={self.role_id}, permission_id={self.permission_id})>"
