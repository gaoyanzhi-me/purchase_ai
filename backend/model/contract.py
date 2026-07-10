# backend/model/contract.py
"""合同 ORM 模型（对齐设计文档 02_ERP_MCP.md 3.3 节）"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import BigInteger, String, Date, DateTime, Text, Numeric, Index
from sqlalchemy.orm import Mapped, mapped_column

from backend.model.base import Base, TimestampMixin


class Contract(Base, TimestampMixin):
    """合同表"""
    __tablename__ = "contract"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    contract_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, comment="合同编号，格式: CT-YYYY-XXXXX")
    contract_type: Mapped[str] = mapped_column(String(32), nullable=False, comment="合同类型: purchase/service/framework/confidentiality")
    contract_status: Mapped[str] = mapped_column(String(32), nullable=False, comment="合同状态")
    title: Mapped[str] = mapped_column(String(256), nullable=False, comment="合同标题")
    party_a: Mapped[str] = mapped_column(String(128), nullable=False, comment="甲方（我方）")
    party_b: Mapped[str] = mapped_column(String(128), nullable=False, comment="乙方（供应商）")
    supplier_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="供应商 ID")
    supplier_name: Mapped[str] = mapped_column(String(128), nullable=False, comment="供应商名称")
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, comment="合同总金额")
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="CNY", comment="币种")
    signed_date: Mapped[Optional[date]] = mapped_column(Date, comment="签订日期")
    effective_date: Mapped[Optional[date]] = mapped_column(Date, comment="生效日期")
    expiry_date: Mapped[Optional[date]] = mapped_column(Date, comment="到期日期")
    payment_terms: Mapped[Optional[str]] = mapped_column(Text, comment="付款条款")
    delivery_terms: Mapped[Optional[str]] = mapped_column(Text, comment="交付条款")
    warranty_terms: Mapped[Optional[str]] = mapped_column(Text, comment="质保条款")
    penalty_terms: Mapped[Optional[str]] = mapped_column(Text, comment="违约条款")
    contract_file_url: Mapped[Optional[str]] = mapped_column(String(512), comment="合同文件 URL")
    department: Mapped[Optional[str]] = mapped_column(String(64), comment="经办部门")
    handler_user_id: Mapped[Optional[int]] = mapped_column(BigInteger, comment="经办人用户 ID")
    handler_name: Mapped[Optional[str]] = mapped_column(String(64), comment="经办人姓名")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="租户 ID")
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="软删除时间")

    __table_args__ = (
        Index("idx_contract_status", "contract_status"),
        Index("idx_contract_supplier_id", "supplier_id"),
        Index("idx_contract_signed_date", "signed_date"),
        Index("idx_contract_effective_date", "effective_date"),
        Index("idx_contract_expiry_date", "expiry_date"),
        Index("idx_contract_tenant_id", "tenant_id"),
        {"comment": "合同表"},
    )
