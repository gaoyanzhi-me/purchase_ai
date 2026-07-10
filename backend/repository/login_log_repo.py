# backend/repository/login_log_repo.py

from typing import List

from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.model.login_log import LoginLog
from backend.repository.base import BaseRepository


class LoginLogRepo(BaseRepository[LoginLog]):
    """登录日志 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(LoginLog, db)

    async def get_by_user_id(
        self, user_id: int, skip: int = 0, limit: int = 20
    ) -> List[LoginLog]:
        result = await self.db.execute(
            select(LoginLog)
            .where(LoginLog.user_id == user_id)
            .order_by(desc(LoginLog.login_at))
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_by_user_id(self, user_id: int) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(LoginLog).where(LoginLog.user_id == user_id)
        )
        return result.scalar_one()
