# backend/model/match_batch.py

import enum
import uuid
from datetime import datetime
from typing import Optional, List

from sqlalchemy import (
    String, Float, Integer, Text, JSON, ForeignKey, Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.model.base import Base, TimestampMixin


class MatchStatus(str, enum.Enum):
    """匹配批次状态"""
    PENDING = "pending"             # 待处理
    PARSING = "parsing"             # 文件解析中
    COMPARING = "comparing"         # 比对中
    COMPLETED = "completed"         # 已完成
    FAILED = "failed"               # 失败


class MatchSeverity(str, enum.Enum):
    """差异严重程度"""
    OK = "ok"
    WARNING = "warning"
    CRITICAL = "critical"


class MatchBatch(Base, TimestampMixin):
    """三单匹配批次主表"""
    __tablename__ = "match_batch"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_no: Mapped[str] = mapped_column(
        String(32), unique=True, nullable=False, index=True,
        default=lambda: f"MB{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}",
        comment="批次编号（MB+时间戳+随机码）",
    )
    session_id: Mapped[Optional[str]] = mapped_column(
        String(64), index=True, comment="关联的会话ID",
    )
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True, comment="创建用户 ID")
    status: Mapped[MatchStatus] = mapped_column(
        SAEnum(MatchStatus), default=MatchStatus.PENDING, nullable=False, comment="批次状态",
    )

    # 三份文件的 MinIO 路径
    po_file_path: Mapped[Optional[str]] = mapped_column(String(500), comment="采购订单文件路径")
    receipt_file_path: Mapped[Optional[str]] = mapped_column(String(500), comment="入库单文件路径")
    invoice_file_path: Mapped[Optional[str]] = mapped_column(String(500), comment="发票文件路径")

    # 原始文件名
    po_file_name: Mapped[Optional[str]] = mapped_column(String(255))
    receipt_file_name: Mapped[Optional[str]] = mapped_column(String(255))
    invoice_file_name: Mapped[Optional[str]] = mapped_column(String(255))

    # 匹配结果摘要
    match_level: Mapped[Optional[str]] = mapped_column(
        String(20), comment="匹配等级：完全匹配/轻微差异/显著差异/严重差异",
    )
    severity: Mapped[Optional[str]] = mapped_column(String(20), comment="OK/Warning/Critical")
    overall_score: Mapped[Optional[float]] = mapped_column(Float, comment="加权总分 0-1")

    # PDF 报告路径
    report_file_path: Mapped[Optional[str]] = mapped_column(String(500))
    report_file_url: Mapped[Optional[str]] = mapped_column(String(500))

    # 详细报告内容（Markdown格式）
    report_content: Mapped[Optional[str]] = mapped_column(Text, comment="详细报告内容")

    # 错误信息
    error_message: Mapped[Optional[str]] = mapped_column(Text)

    # 关联
    documents: Mapped[List["MatchDocument"]] = relationship(
        "MatchDocument", back_populates="batch", cascade="all, delete-orphan",
    )
    discrepancies: Mapped[List["MatchDiscrepancy"]] = relationship(
        "MatchDiscrepancy", back_populates="batch", cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<MatchBatch {self.batch_no} [{self.status}]>"


class MatchDocument(Base, TimestampMixin):
    """匹配批次中的单份文档解析结果"""
    __tablename__ = "match_document"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("match_batch.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    doc_type: Mapped[str] = mapped_column(
        String(20), nullable=False, comment="purchase_order / receipt / invoice",
    )

    # 源文件信息
    file_name: Mapped[Optional[str]] = mapped_column(String(255))
    file_path: Mapped[Optional[str]] = mapped_column(String(500))

    # 视觉模型提取的结构化字段（JSON）
    extracted_fields: Mapped[Optional[dict]] = mapped_column(JSON, comment="视觉模型提取的原始字段")
    extraction_confidence: Mapped[Optional[float]] = mapped_column(Float, default=0.0)

    # 标准化后的关键字段（方便直接查询比对）
    doc_no: Mapped[Optional[str]] = mapped_column(String(100), comment="单号")
    doc_date: Mapped[Optional[str]] = mapped_column(String(50), comment="日期")
    supplier_name: Mapped[Optional[str]] = mapped_column(String(200))
    buyer_name: Mapped[Optional[str]] = mapped_column(String(200))
    total_amount: Mapped[Optional[float]] = mapped_column(Float)
    total_quantity: Mapped[Optional[float]] = mapped_column(Float)
    items_json: Mapped[Optional[dict]] = mapped_column(JSON, comment="物料明细")

    # 关联
    batch: Mapped["MatchBatch"] = relationship("MatchBatch", back_populates="documents")

    def __repr__(self) -> str:
        return f"<MatchDocument #{self.id} {self.doc_type}>"


class MatchDiscrepancy(Base, TimestampMixin):
    """匹配差异明细"""
    __tablename__ = "match_discrepancy"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("match_batch.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    dimension: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="比对维度：数量/金额/物料/日期",
    )
    severity: Mapped[str] = mapped_column(
        String(20), nullable=False, default="warning", comment="ok/warning/critical",
    )
    description: Mapped[Optional[str]] = mapped_column(Text, comment="差异描述")
    detail: Mapped[Optional[dict]] = mapped_column(JSON, comment="差异详情 JSON")

    # 关联
    batch: Mapped["MatchBatch"] = relationship("MatchBatch", back_populates="discrepancies")

    def __repr__(self) -> str:
        return f"<MatchDiscrepancy #{self.id} {self.dimension} [{self.severity}]>"
