# backend/model/budget.py
"""预算 ORM 模型"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import BigInteger, String, Date, DateTime, Numeric, Index
from sqlalchemy.orm import Mapped, mapped_column
from backend.model.base import Base, TimestampMixin


class Budget(Base):
    """预算表"""
    __tablename__ = "budget"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    department: Mapped[str] = mapped_column(String(64), nullable=False, comment="部门")
    budget_year: Mapped[int] = mapped_column(nullable=False, comment="预算年度")
    budget_total: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, comment="预算总额")
    budget_used: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, default=0, comment="已使用金额")
    budget_available: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, comment="可用金额")
    budget_category: Mapped[Optional[str]] = mapped_column(String(64), comment="预算类别")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active", comment="状态: active/frozen/closed")
    approver: Mapped[Optional[str]] = mapped_column(String(64), comment="审批人")
    remark: Mapped[Optional[str]] = mapped_column(String(256), comment="备注")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="租户 ID")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    __table_args__ = (
        Index("idx_budget_department", "department"),
        Index("idx_budget_year", "budget_year"),
        Index("idx_budget_department_year", "department", "budget_year", unique=True),
        Index("idx_budget_tenant_id", "tenant_id"),
        {"comment": "预算表"},
    )


class BudgetTransaction(Base):
    """预算使用记录表"""
    __tablename__ = "budget_transaction"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    budget_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="关联预算 ID")
    department: Mapped[str] = mapped_column(String(64), nullable=False, comment="部门")
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, comment="使用金额")
    transaction_type: Mapped[str] = mapped_column(String(32), nullable=False, comment="交易类型: allocate/freeze/release/expense")
    reference_no: Mapped[Optional[str]] = mapped_column(String(64), comment="关联单号")
    description: Mapped[Optional[str]] = mapped_column(String(256), comment="描述")
    operator: Mapped[Optional[str]] = mapped_column(String(64), comment="操作人")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="租户 ID")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, comment="创建时间")

    __table_args__ = (
        Index("idx_bt_budget_id", "budget_id"),
        Index("idx_bt_department", "department"),
        Index("idx_bt_created_at", "created_at"),
        Index("idx_bt_tenant_id", "tenant_id"),
        {"comment": "预算使用记录表"},
    )
