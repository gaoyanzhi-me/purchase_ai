# backend/repository/invoice_repo.py

from typing import Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.repository.base import BaseRepository
from backend.model.invoice import Invoice


class InvoiceRepo(BaseRepository[Invoice]):
    """发票 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(Invoice, db)

    async def get_by_invoice_no(self, invoice_no: str) -> Optional[Invoice]:
        """根据发票号查询发票，排除已软删除"""
        result = await self.db.execute(
            select(Invoice).where(
                and_(
                    Invoice.invoice_no == invoice_no,
                    Invoice.deleted_at.is_(None),
                )
            )
        )
        return result.scalar_one_or_none()
