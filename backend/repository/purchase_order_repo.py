# backend/repository/purchase_order_repo.py

from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List, Tuple
from sqlalchemy import select, and_, or_, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.repository.base import BaseRepository
from backend.model.purchase_order import PurchaseOrder, PurchaseOrderItem


class PurchaseOrderRepo(BaseRepository[PurchaseOrder]):
    """采购订单 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(PurchaseOrder, db)

    async def get_by_order_no(self, order_no: str) -> Optional[PurchaseOrder]:
        """根据订单号查询采购订单（含明细），排除已软删除"""
        result = await self.db.execute(
            select(PurchaseOrder).where(
                and_(
                    PurchaseOrder.order_no == order_no,
                    PurchaseOrder.deleted_at.is_(None),
                )
            )
        )
        return result.scalar_one_or_none()

    async def get_items_by_order_id(self, order_id: int) -> List[PurchaseOrderItem]:
        """根据订单 ID 查询采购订单明细，按行号排序"""
        result = await self.db.execute(
            select(PurchaseOrderItem)
            .where(PurchaseOrderItem.order_id == order_id)
            .order_by(PurchaseOrderItem.item_no.asc())
        )
        return list(result.scalars().all())

    async def search_history(
        self,
        keywords: Optional[str] = None,
        item_category: Optional[str] = None,
        department: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
        tenant_id: Optional[int] = None,
    ) -> Tuple[List[dict], int]:
        """搜索历史采购记录（JOIN PurchaseOrder + PurchaseOrderItem）"""
        conditions = [PurchaseOrder.deleted_at.is_(None)]

        if tenant_id is not None:
            conditions.append(PurchaseOrder.tenant_id == tenant_id)

        if department:
            conditions.append(PurchaseOrder.department == department)

        if date_from:
            conditions.append(PurchaseOrder.created_at >= datetime.fromisoformat(date_from))
        if date_to:
            conditions.append(PurchaseOrder.created_at <= datetime.fromisoformat(date_to))

        if keywords:
            conditions.append(
                or_(
                    PurchaseOrderItem.item_name.ilike(f"%{keywords}%"),
                    PurchaseOrderItem.item_code.ilike(f"%{keywords}%"),
                    PurchaseOrder.order_no.ilike(f"%{keywords}%"),
                )
            )

        if item_category:
            conditions.append(PurchaseOrderItem.item_category == item_category)

        # 基础查询（JOIN）
        base_query = (
            select(
                PurchaseOrder.id,
                PurchaseOrder.order_no,
                PurchaseOrder.order_status,
                PurchaseOrder.supplier_name,
                PurchaseOrder.department,
                PurchaseOrder.total_amount,
                PurchaseOrder.currency,
                PurchaseOrder.created_at,
                PurchaseOrderItem.item_no,
                PurchaseOrderItem.item_name,
                PurchaseOrderItem.item_code,
                PurchaseOrderItem.item_category,
                PurchaseOrderItem.quantity,
                PurchaseOrderItem.unit_price,
                PurchaseOrderItem.subtotal_amount,
            )
            .join(PurchaseOrderItem, PurchaseOrderItem.order_id == PurchaseOrder.id)
        )

        count_query = base_query
        if keywords or item_category:
            # 当有关键词或品类筛选时，JOIN 必须存在
            pass

        query = base_query.where(and_(*conditions))
        count_query = select(func.count()).select_from(query.subquery())

        # 获取总数
        total_result = await self.db.execute(count_query)
        total = total_result.scalar_one()

        # 分页查询
        result = await self.db.execute(
            query.order_by(desc(PurchaseOrder.created_at)).offset(offset).limit(limit)
        )
        rows = result.all()

        # 转换为 dict 列表
        items = []
        for row in rows:
            items.append({
                "id": row[0],
                "order_no": row[1],
                "order_status": row[2],
                "supplier_name": row[3],
                "department": row[4],
                "total_amount": float(row[5]) if isinstance(row[5], Decimal) else row[5],
                "currency": row[6],
                "created_at": row[7].isoformat() if isinstance(row[7], datetime) else row[7],
                "item_no": row[8],
                "item_name": row[9],
                "item_code": row[10],
                "item_category": row[11],
                "quantity": float(row[12]) if isinstance(row[12], Decimal) else float(row[12]),
                "unit_price": float(row[13]) if isinstance(row[13], Decimal) else float(row[13]),
                "subtotal_amount": float(row[14]) if isinstance(row[14], Decimal) else row[14],
            })

        return items, total
