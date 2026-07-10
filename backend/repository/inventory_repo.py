# backend/repository/inventory_repo.py

from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List, Tuple
from sqlalchemy import select, and_, or_, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.repository.base import BaseRepository
from backend.model.inventory import Stock, StockTransaction


class InventoryRepo(BaseRepository[Stock]):
    """库存 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(Stock, db)

    async def get_by_material_code(self, material_code: str) -> Optional[Stock]:
        """根据物料编码查询库存"""
        result = await self.db.execute(
            select(Stock).where(Stock.material_code == material_code)
        )
        return result.scalar_one_or_none()

    async def search(
        self,
        keyword: Optional[str] = None,
        category: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[Stock], int]:
        """搜索库存（模糊搜索，分页）"""
        conditions = []
        if keyword:
            conditions.append(
                or_(
                    Stock.material_code.ilike(f"%{keyword}%"),
                    Stock.material_name.ilike(f"%{keyword}%"),
                )
            )
        if category:
            conditions.append(Stock.category == category)

        # 获取总数
        if conditions:
            count_result = await self.db.execute(
                select(func.count()).select_from(Stock).where(and_(*conditions))
            )
            total = count_result.scalar_one()
            query = select(Stock).where(and_(*conditions))
        else:
            count_result = await self.db.execute(
                select(func.count()).select_from(Stock)
            )
            total = count_result.scalar_one()
            query = select(Stock)

        # 分页
        result = await self.db.execute(
            query.order_by(Stock.material_code.asc()).offset(offset).limit(limit)
        )
        items = list(result.scalars().all())

        return items, total

    async def get_low_stock(self, warehouse_id: Optional[int] = None) -> List[Stock]:
        """获取低库存预警（当前库存 <= 安全库存）"""
        conditions = [
            Stock.current_quantity <= Stock.safety_stock,
            Stock.status == "active",
        ]
        if warehouse_id is not None:
            conditions.append(Stock.warehouse_id == warehouse_id)

        result = await self.db.execute(
            select(Stock).where(and_(*conditions))
        )
        return list(result.scalars().all())

    async def get_transaction_history(
        self,
        material_code: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 50,
    ) -> List[StockTransaction]:
        """查询出入库历史记录"""
        conditions = []
        if material_code:
            conditions.append(StockTransaction.material_code == material_code)
        if start_date:
            conditions.append(StockTransaction.created_at >= datetime.fromisoformat(start_date))
        if end_date:
            conditions.append(StockTransaction.created_at <= datetime.fromisoformat(end_date))

        if conditions:
            query = select(StockTransaction).where(and_(*conditions))
        else:
            query = select(StockTransaction)

        result = await self.db.execute(
            query.order_by(desc(StockTransaction.created_at)).limit(limit)
        )
        return list(result.scalars().all())
