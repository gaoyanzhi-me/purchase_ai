# backend/model/invoice.py
"""发票 ORM 模型（对齐设计文档 02_ERP_MCP.md 3.4 节）"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional, Any

from sqlalchemy import BigInteger, String, Date, DateTime, Numeric, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column

from backend.model.base import Base, TimestampMixin


class Invoice(Base, TimestampMixin):
    """发票表"""
    __tablename__ = "invoice"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    invoice_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, comment="发票号")
    invoice_type: Mapped[str] = mapped_column(String(32), nullable=False, comment="发票类型: vat_special/vat_normal/electronic/receipt")
    invoice_status: Mapped[str] = mapped_column(String(32), nullable=False, comment="发票状态")
    invoice_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, comment="发票金额（不含税）")
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, comment="税额")
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, comment="价税合计")
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="CNY", comment="币种")
    invoice_date: Mapped[date] = mapped_column(Date, nullable=False, comment="开票日期")
    due_date: Mapped[Optional[date]] = mapped_column(Date, comment="到期日期")
    supplier_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="供应商 ID")
    supplier_name: Mapped[str] = mapped_column(String(128), nullable=False, comment="供应商名称")
    supplier_tax_no: Mapped[Optional[str]] = mapped_column(String(32), comment="供应商税号")
    purchase_order_no: Mapped[Optional[str]] = mapped_column(String(32), comment="关联采购订单号")
    contract_no: Mapped[Optional[str]] = mapped_column(String(32), comment="关联合同号")
    invoice_file_url: Mapped[Optional[str]] = mapped_column(String(512), comment="发票文件 URL")
    ocr_result: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, comment="OCR 识别结果")
    verified_by: Mapped[Optional[int]] = mapped_column(BigInteger, comment="审核人用户 ID")
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="审核时间")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="租户 ID")
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="软删除时间")

    __table_args__ = (
        Index("idx_invoice_status", "invoice_status"),
        Index("idx_invoice_supplier_id", "supplier_id"),
        Index("idx_invoice_po_no", "purchase_order_no"),
        Index("idx_invoice_contract_no", "contract_no"),
        Index("idx_invoice_date", "invoice_date"),
        Index("idx_invoice_tenant_id", "tenant_id"),
        {"comment": "发票表"},
    )
