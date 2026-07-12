# backend/repository/match_batch_repo.py

from typing import Optional, List

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.model.match_batch import MatchBatch, MatchDocument, MatchDiscrepancy
from backend.repository.base import BaseRepository


class MatchBatchRepo(BaseRepository[MatchBatch]):
    """匹配批次 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(MatchBatch, db)

    async def get_by_batch_no(self, batch_no: str) -> Optional[MatchBatch]:
        stmt = select(MatchBatch).where(MatchBatch.batch_no == batch_no)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_user(
        self, user_id: int, limit: int = 20, offset: int = 0,
    ) -> List[MatchBatch]:
        stmt = (
            select(MatchBatch)
            .where(MatchBatch.user_id == user_id)
            .order_by(desc(MatchBatch.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def list_by_session_id(self, session_id: str) -> List[MatchBatch]:
        """查询指定 session 下的所有匹配批次"""
        stmt = (
            select(MatchBatch)
            .where(MatchBatch.session_id == session_id)
            .order_by(desc(MatchBatch.created_at))
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def update_status(self, batch_id: int, status: str) -> None:
        batch = await self.get_by_id(batch_id)
        if batch:
            batch.status = status
            await self.db.flush()


class MatchDocumentRepo(BaseRepository[MatchDocument]):
    """匹配文档 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(MatchDocument, db)

    async def list_by_batch(self, batch_id: int) -> List[MatchDocument]:
        stmt = select(MatchDocument).where(MatchDocument.batch_id == batch_id)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_batch_and_type(
        self, batch_id: int, doc_type: str,
    ) -> Optional[MatchDocument]:
        stmt = select(MatchDocument).where(
            MatchDocument.batch_id == batch_id,
            MatchDocument.doc_type == doc_type,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()


class MatchDiscrepancyRepo(BaseRepository[MatchDiscrepancy]):
    """匹配差异 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(MatchDiscrepancy, db)

    async def list_by_batch(self, batch_id: int) -> List[MatchDiscrepancy]:
        stmt = select(MatchDiscrepancy).where(MatchDiscrepancy.batch_id == batch_id)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def delete_by_batch(self, batch_id: int) -> int:
        stmt = select(MatchDiscrepancy).where(MatchDiscrepancy.batch_id == batch_id)
        result = await self.db.execute(stmt)
        records = result.scalars().all()
        for r in records:
            await self.db.delete(r)
        return len(records)
