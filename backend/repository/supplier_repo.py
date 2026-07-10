# backend/repository/supplier_repo.py

from decimal import Decimal
from typing import Optional, List, Tuple
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.repository.base import BaseRepository
from backend.model.supplier import (
    Supplier,
    SupplierQualification,
    SupplierQuotation,
    SupplierDeliveryRecord,
    SupplierQualityMetric,
)


class SupplierRepo(BaseRepository[Supplier]):
    """供应商 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(Supplier, db)

    async def get_by_id(self, supplier_id: int) -> Optional[Supplier]:
        """根据 ID 查询供应商，排除已软删除"""
        result = await self.db.execute(
            select(Supplier).where(
                and_(
                    Supplier.id == supplier_id,
                    Supplier.deleted_at.is_(None),
                )
            )
        )
        return result.scalar_one_or_none()

    async def get_list(
        self,
        category: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Supplier], int]:
        """获取供应商列表（分页），排除已软删除，支持品类筛选"""
        conditions = [Supplier.deleted_at.is_(None)]
        if category:
            conditions.append(Supplier.category == category)

        # 获取总数
        count_result = await self.db.execute(
            select(func.count()).select_from(Supplier).where(and_(*conditions))
        )
        total = count_result.scalar_one()

        # 分页查询
        offset = (page - 1) * page_size
        result = await self.db.execute(
            select(Supplier)
            .where(and_(*conditions))
            .order_by(Supplier.id.desc())
            .offset(offset)
            .limit(page_size)
        )
        items = list(result.scalars().all())

        return items, total

    async def get_qualifications(self, supplier_id: int) -> List[SupplierQualification]:
        """查询供应商资质"""
        result = await self.db.execute(
            select(SupplierQualification).where(
                SupplierQualification.supplier_id == supplier_id
            )
        )
        return list(result.scalars().all())

    async def get_quotations(self, supplier_id: int) -> List[SupplierQuotation]:
        """查询供应商报价记录"""
        result = await self.db.execute(
            select(SupplierQuotation).where(
                SupplierQuotation.supplier_id == supplier_id
            )
        )
        return list(result.scalars().all())

    async def get_delivery_records(self, supplier_id: int) -> List[SupplierDeliveryRecord]:
        """查询供应商交付记录"""
        result = await self.db.execute(
            select(SupplierDeliveryRecord).where(
                SupplierDeliveryRecord.supplier_id == supplier_id
            )
        )
        return list(result.scalars().all())

    async def get_quality_metrics(self, supplier_id: int) -> List[SupplierQualityMetric]:
        """查询供应商质量指标"""
        result = await self.db.execute(
            select(SupplierQualityMetric).where(
                SupplierQualityMetric.supplier_id == supplier_id
            )
        )
        return list(result.scalars().all())

    async def get_on_time_rate(self, supplier_id: int) -> float:
        """计算供应商按时交付率"""
        result = await self.db.execute(
            select(
                func.count().label("total"),
                func.sum(func.if_(SupplierDeliveryRecord.is_on_time, 1, 0)).label("on_time"),
            ).where(SupplierDeliveryRecord.supplier_id == supplier_id)
        )
        row = result.one()
        total = row[0]
        on_time = row[1]
        if total == 0:
            return 0.0
        return round(float(on_time) / float(total) * 100, 2)
