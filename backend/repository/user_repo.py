# backend/repository/user_repo.py

from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.model.user import User
from backend.repository.base import BaseRepository


class UserRepo(BaseRepository[User]):
    """用户 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(User, db)

    async def get_by_username(self, username: str) -> Optional[User]:
        result = await self.db.execute(
            select(User).where(
                User.username == username,
                User.is_deleted == False,
            )
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(
            select(User).where(
                User.email == email,
                User.is_deleted == False,
            )
        )
        return result.scalar_one_or_none()

    async def exists_by_username(self, username: str) -> bool:
        result = await self.db.execute(
            select(User.id).where(
                User.username == username,
                User.is_deleted == False,
            )
        )
        return result.scalar_one_or_none() is not None

    async def exists_by_email(self, email: str) -> bool:
        result = await self.db.execute(
            select(User.id).where(
                User.email == email,
                User.is_deleted == False,
            )
        )
        return result.scalar_one_or_none() is not None

    async def update_last_login(self, user_id: int) -> None:
        from datetime import datetime
        user = await self.get_by_id(user_id)
        if user:
            user.last_login_at = datetime.now()
            await self.db.flush()
