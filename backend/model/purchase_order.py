# backend/model/purchase_order.py
"""采购订单 ORM 模型（对齐设计文档 02_ERP_MCP.md 3.1/3.2 节）"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List

from sqlalchemy import (
    BigInteger, String, Integer, Date, DateTime, Text, Numeric,
    ForeignKey, Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.model.base import Base, TimestampMixin


class PurchaseOrder(Base, TimestampMixin):
    """采购订单表"""
    __tablename__ = "purchase_order"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, comment="采购订单号，格式: PO-YYYY-XXXXX")
    order_type: Mapped[str] = mapped_column(String(32), nullable=False, comment="订单类型: normal/urgent/framework")
    order_status: Mapped[str] = mapped_column(String(32), nullable=False, comment="订单状态")
    supplier_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="供应商 ID")
    supplier_name: Mapped[str] = mapped_column(String(128), nullable=False, comment="供应商名称")
    department: Mapped[str] = mapped_column(String(64), nullable=False, comment="申请部门")
    applicant_user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="申请人用户 ID")
    applicant_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="申请人姓名")
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, comment="订单总金额")
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="CNY", comment="币种")
    tax_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 2), default=0, comment="税额")
    expected_delivery_date: Mapped[Optional[date]] = mapped_column(Date, comment="预计交付日期")
    actual_delivery_date: Mapped[Optional[date]] = mapped_column(Date, comment="实际交付日期")
    payment_terms: Mapped[Optional[str]] = mapped_column(String(64), comment="付款条件")
    delivery_address: Mapped[Optional[str]] = mapped_column(String(256), comment="交付地址")
    remarks: Mapped[Optional[str]] = mapped_column(Text, comment="备注")
    budget_item_id: Mapped[Optional[int]] = mapped_column(BigInteger, comment="关联预算项目 ID")
    contract_id: Mapped[Optional[int]] = mapped_column(BigInteger, comment="关联合同 ID")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="租户 ID")
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="软删除时间")

    # 关系
    items: Mapped[List["PurchaseOrderItem"]] = relationship(back_populates="order", lazy="selectin")

    __table_args__ = (
        Index("idx_po_status", "order_status"),
        Index("idx_po_supplier_id", "supplier_id"),
        Index("idx_po_department", "department"),
        Index("idx_po_applicant_user_id", "applicant_user_id"),
        Index("idx_po_created_at", "created_at"),
        Index("idx_po_expected_delivery_date", "expected_delivery_date"),
        Index("idx_po_tenant_id", "tenant_id"),
        {"comment": "采购订单表"},
    )


class PurchaseOrderItem(Base):
    """采购订单明细表"""
    __tablename__ = "purchase_order_item"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("purchase_order.id"), nullable=False)
    order_no: Mapped[str] = mapped_column(String(32), nullable=False, comment="订单号（冗余）")
    item_no: Mapped[int] = mapped_column(Integer, nullable=False, comment="明细行号")
    item_name: Mapped[str] = mapped_column(String(256), nullable=False, comment="物品名称")
    item_code: Mapped[Optional[str]] = mapped_column(String(64), comment="物品编码（物料编码）")
    item_category: Mapped[Optional[str]] = mapped_column(String(64), comment="物品类别")
    spec: Mapped[Optional[str]] = mapped_column(Text, comment="规格型号描述")
    unit: Mapped[str] = mapped_column(String(32), nullable=False, default="件", comment="单位")
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False, comment="数量")
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False, comment="单价")
    subtotal_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, comment="小计金额")
    tax_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), default=0, comment="税率（%）")
    expected_delivery_date: Mapped[Optional[date]] = mapped_column(Date, comment="预计到货日期")
    actual_received_quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), default=0, comment="实际收货数量")
    received_date: Mapped[Optional[date]] = mapped_column(Date, comment="收货日期")

    # 关系
    order: Mapped["PurchaseOrder"] = relationship(back_populates="items")

    __table_args__ = (
        Index("idx_poi_order_id", "order_id"),
        Index("idx_poi_item_code", "item_code"),
        Index("idx_poi_item_category", "item_category"),
        {"comment": "采购订单明细表"},
    )
