# backend/repository/session_repo.py
"""会话 (ChatSession) 数据访问层"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import select, update, delete, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.model.session import ChatSession


class SessionRepo:
    """会话仓库"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, session: ChatSession) -> ChatSession:
        """创建会话"""
        self.db.add(session)
        await self.db.flush()
        await self.db.refresh(session)
        return session

    async def get_by_session_id(self, session_id: str) -> Optional[ChatSession]:
        """根据 session_id 查询"""
        stmt = select(ChatSession).where(
            ChatSession.session_id == session_id,
            ChatSession.is_deleted == False,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_user(
        self,
        user_id: int,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[ChatSession]:
        """按用户分页查会话列表（按最后消息时间倒序）"""
        conditions = [
            ChatSession.user_id == user_id,
            ChatSession.is_deleted == False,
        ]
        if status:
            conditions.append(ChatSession.status == status)

        stmt = (
            select(ChatSession)
            .where(*conditions)
            .order_by(desc(ChatSession.last_message_at), desc(ChatSession.id))
            .offset(offset)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def count_by_user(self, user_id: int, status: Optional[str] = None) -> int:
        """统计用户会话数"""
        conditions = [
            ChatSession.user_id == user_id,
            ChatSession.is_deleted == False,
        ]
        if status:
            conditions.append(ChatSession.status == status)

        stmt = select(func.count()).where(*conditions)
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def update_title(self, session_id: str, title: str) -> bool:
        """更新会话标题"""
        stmt = (
            update(ChatSession)
            .where(ChatSession.session_id == session_id)
            .values(title=title)
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0

    async def update_last_message(
        self, session_id: str, message: str, message_count_delta: int = 1
    ) -> bool:
        """更新最后一条消息摘要 & 消息计数"""
        now = datetime.now()
        stmt = (
            update(ChatSession)
            .where(ChatSession.session_id == session_id)
            .values(
                last_message=message[:200] if message else None,
                last_message_at=now,
                message_count=ChatSession.message_count + message_count_delta,
            )
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0

    async def archive(self, session_id: str) -> bool:
        """归档会话（软删除）"""
        stmt = (
            update(ChatSession)
            .where(ChatSession.session_id == session_id)
            .values(status="archived")
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0

    async def delete(self, session_id: str) -> bool:
        """软删除会话"""
        stmt = (
            update(ChatSession)
            .where(ChatSession.session_id == session_id)
            .values(is_deleted=True)
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0
