# backend/repository/user_repo.py

from datetime import datetime
from typing import Optional, List, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.model.user import User
from backend.model.role import Role, UserRole
from backend.model.permission import Permission, RolePermission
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
        user = await self.get_by_id(user_id)
        if user:
            user.last_login_at = datetime.now()
            await self.db.flush()

    async def get_user_roles(self, user_id: int) -> List[str]:
        """查询用户拥有的角色编码列表"""
        stmt = (
            select(Role.role_code)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(UserRole.user_id == user_id, Role.is_active == True)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_user_permissions(self, user_id: int) -> List[str]:
        """查询用户拥有的权限编码列表"""
        stmt = (
            select(Permission.permission_code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(UserRole, UserRole.role_id == RolePermission.role_id)
            .where(UserRole.user_id == user_id, Permission.is_active == True)
            .distinct()
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
