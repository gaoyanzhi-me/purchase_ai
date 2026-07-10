# backend/model/supplier.py
"""供应商 ORM 模型"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import BigInteger, String, Date, DateTime, Text, Numeric, Index
from sqlalchemy.orm import Mapped, mapped_column

from backend.model.base import Base, TimestampMixin


class Supplier(Base, TimestampMixin):
    """供应商信息表"""
    __tablename__ = "supplier"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    supplier_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, comment="供应商编码")
    supplier_name: Mapped[str] = mapped_column(String(128), nullable=False, comment="供应商名称")
    category: Mapped[Optional[str]] = mapped_column(String(64), comment="供应商类别")
    contact: Mapped[Optional[str]] = mapped_column(String(64), comment="联系人")
    phone: Mapped[Optional[str]] = mapped_column(String(20), comment="联系电话")
    email: Mapped[Optional[str]] = mapped_column(String(100), comment="邮箱")
    address: Mapped[Optional[str]] = mapped_column(String(256), comment="地址")
    registered_capital: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 2), comment="注册资本")
    established_year: Mapped[Optional[int]] = mapped_column(comment="成立年份")
    business_scope: Mapped[Optional[str]] = mapped_column(Text, comment="经营范围")
    tax_no: Mapped[Optional[str]] = mapped_column(String(32), comment="税号")
    legal_representative: Mapped[Optional[str]] = mapped_column(String(64), comment="法定代表人")
    supplier_status: Mapped[str] = mapped_column(String(32), nullable=False, default="active", comment="状态: active/inactive/blacklisted")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="租户 ID")
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="软删除时间")

    __table_args__ = (
        Index("idx_supplier_code", "supplier_code"),
        Index("idx_supplier_category", "category"),
        Index("idx_supplier_status", "supplier_status"),
        Index("idx_supplier_tenant_id", "tenant_id"),
        {"comment": "供应商信息表"},
    )


class SupplierQualification(Base):
    """供应商资质表"""
    __tablename__ = "supplier_qualification"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    supplier_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="供应商 ID")
    qualification_name: Mapped[str] = mapped_column(String(128), nullable=False, comment="资质名称")
    qualification_type: Mapped[str] = mapped_column(String(64), nullable=False, comment="资质类型")
    issuing_authority: Mapped[Optional[str]] = mapped_column(String(128), comment="颁发机构")
    certification_date: Mapped[Optional[date]] = mapped_column(Date, comment="认证日期")
    expiry_date: Mapped[Optional[date]] = mapped_column(Date, comment="到期日期")
    qualification_level: Mapped[Optional[str]] = mapped_column(String(32), comment="资质等级")
    attachment_url: Mapped[Optional[str]] = mapped_column(String(512), comment="附件 URL")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="租户 ID")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, comment="创建时间")

    __table_args__ = (
        Index("idx_sq_supplier_id", "supplier_id"),
        Index("idx_sq_tenant_id", "tenant_id"),
        {"comment": "供应商资质表"},
    )


class SupplierQuotation(Base):
    """供应商报价表"""
    __tablename__ = "supplier_quotation"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    supplier_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="供应商 ID")
    item_name: Mapped[str] = mapped_column(String(256), nullable=False, comment="物品名称")
    item_code: Mapped[Optional[str]] = mapped_column(String(64), comment="物品编码")
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False, comment="单价")
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="CNY", comment="币种")
    discount: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4), default=0, comment="折扣率")
    final_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), comment="折后单价")
    min_quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), comment="最小起订量")
    valid_from: Mapped[Optional[date]] = mapped_column(Date, comment="有效期开始")
    valid_until: Mapped[Optional[date]] = mapped_column(Date, comment="有效期截止")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="租户 ID")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, comment="创建时间")

    __table_args__ = (
        Index("idx_sqo_supplier_id", "supplier_id"),
        Index("idx_sqo_item_code", "item_code"),
        Index("idx_sqo_tenant_id", "tenant_id"),
        {"comment": "供应商报价表"},
    )


class SupplierDeliveryRecord(Base):
    """供应商交付记录表"""
    __tablename__ = "supplier_delivery_record"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    supplier_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="供应商 ID")
    order_no: Mapped[Optional[str]] = mapped_column(String(32), comment="关联订单号")
    promised_date: Mapped[Optional[date]] = mapped_column(Date, comment="承诺交付日期")
    actual_date: Mapped[Optional[date]] = mapped_column(Date, comment="实际交付日期")
    is_on_time: Mapped[bool] = mapped_column(default=True, comment="是否按时")
    delay_days: Mapped[int] = mapped_column(default=0, comment="延迟天数")
    total_quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), comment="总数量")
    delivered_quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), comment="已交付数量")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="租户 ID")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, comment="创建时间")

    __table_args__ = (
        Index("idx_sdr_supplier_id", "supplier_id"),
        Index("idx_sdr_order_no", "order_no"),
        Index("idx_sdr_tenant_id", "tenant_id"),
        {"comment": "供应商交付记录表"},
    )


class SupplierQualityMetric(Base):
    """供应商质量指标表"""
    __tablename__ = "supplier_quality_metric"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    supplier_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="供应商 ID")
    total_inspected: Mapped[int] = mapped_column(default=0, comment="总检验数量")
    passed_quantity: Mapped[int] = mapped_column(default=0, comment="合格数量")
    qualification_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4), comment="合格率")
    return_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4), comment="退货率")
    complaint_count: Mapped[int] = mapped_column(default=0, comment="投诉次数")
    quality_grade: Mapped[Optional[str]] = mapped_column(String(8), comment="质量等级: A/B/C/D")
    period_start: Mapped[Optional[date]] = mapped_column(Date, comment="统计周期开始")
    period_end: Mapped[Optional[date]] = mapped_column(Date, comment="统计周期结束")
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="租户 ID")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, comment="创建时间")

    __table_args__ = (
        Index("idx_sqm_supplier_id", "supplier_id"),
        Index("idx_sqm_tenant_id", "tenant_id"),
        {"comment": "供应商质量指标表"},
    )
