# backend/model/inventory.py
"""库存 ORM 模型"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import BigInteger, String, Date, DateTime, Numeric, Index, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column
from backend.model.base import Base, TimestampMixin


class Stock(Base):
    """库存表"""
    __tablename__ = "stock"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    material_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, comment="物料编码")
    material_name: Mapped[str] = mapped_column(String(256), nullable=False, comment="物料名称")
    spec: Mapped[Optional[str]] = mapped_column(String(256), comment="规格型号")
    category: Mapped[Optional[str]] = mapped_column(String(64), comment="物料类别")
    unit: Mapped[str] = mapped_column(String(32), nullable=False, default="件", comment="单位")
    current_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False, default=0, comment="当前库存数量")
    safety_stock: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=0, comment="安全库存")
    max_stock: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), comment="最大库存")
    warehouse_id: Mapped[Optional[int]] = mapped_column(BigInteger, comment="仓库 ID")
    warehouse_name: Mapped[Optional[str]] = mapped_column(String(128), comment="仓库名称")
    location: Mapped[Optional[str]] = mapped_column(String(64), comment="库位")
    last_restock_date: Mapped[Optional[date]] = mapped_column(Date, comment="最后入库日期")
    last_outbound_date: Mapped[Optional[date]] = mapped_column(Date, comment="最后出库日期")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active", comment="状态: active/frozen/discontinued")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="租户 ID")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    __table_args__ = (
        Index("idx_stock_material_code", "material_code"),
        Index("idx_stock_category", "category"),
        Index("idx_stock_warehouse_id", "warehouse_id"),
        Index("idx_stock_status", "status"),
        Index("idx_stock_tenant_id", "tenant_id"),
        {"comment": "库存表"},
    )


class StockTransaction(Base):
    """库存出入库记录表"""
    __tablename__ = "stock_transaction"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    material_code: Mapped[str] = mapped_column(String(64), nullable=False, comment="物料编码")
    transaction_type: Mapped[str] = mapped_column(String(32), nullable=False, comment="交易类型: inbound/outbound/transfer/adjustment")
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False, comment="数量（正数为入库，负数为出库）")
    balance_after: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), comment="交易后余额")
    reference_no: Mapped[Optional[str]] = mapped_column(String(64), comment="关联单号")
    reference_type: Mapped[Optional[str]] = mapped_column(String(32), comment="关联类型: purchase_order/receipt/sales_order/transfer")
    warehouse_id: Mapped[Optional[int]] = mapped_column(BigInteger, comment="仓库 ID")
    operator: Mapped[Optional[str]] = mapped_column(String(64), comment="操作人")
    remark: Mapped[Optional[str]] = mapped_column(String(256), comment="备注")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="租户 ID")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, comment="创建时间")

    __table_args__ = (
        Index("idx_st_material_code", "material_code"),
        Index("idx_st_transaction_type", "transaction_type"),
        Index("idx_st_created_at", "created_at"),
        Index("idx_st_tenant_id", "tenant_id"),
        {"comment": "库存出入库记录表"},
    )
