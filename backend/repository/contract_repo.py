# backend/repository/contract_repo.py

from typing import Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.repository.base import BaseRepository
from backend.model.contract import Contract


class ContractRepo(BaseRepository[Contract]):
    """合同 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(Contract, db)

    async def get_by_contract_no(self, contract_no: str) -> Optional[Contract]:
        """根据合同号查询合同，排除已软删除"""
        result = await self.db.execute(
            select(Contract).where(
                and_(
                    Contract.contract_no == contract_no,
                    Contract.deleted_at.is_(None),
                )
            )
        )
        return result.scalar_one_or_none()
