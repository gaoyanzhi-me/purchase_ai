# backend/repository/conversation_memory_repo.py

from typing import List, Optional

from sqlalchemy import select, desc, func, or_, delete
from sqlalchemy.ext.asyncio import AsyncSession

from backend.model.conversation_memory import ConversationMemory
from backend.repository.base import BaseRepository


class ConversationMemoryRepo(BaseRepository[ConversationMemory]):
    """对话记忆 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(ConversationMemory, db)

    async def get_recent_by_user(
        self, user_id: int, limit: int = 5
    ) -> List[ConversationMemory]:
        """获取用户最近 N 条记忆"""
        result = await self.db.execute(
            select(ConversationMemory)
            .where(ConversationMemory.user_id == user_id)
            .order_by(desc(ConversationMemory.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def search_by_keywords(
        self, user_id: int, keywords: List[str], limit: int = 5
    ) -> List[ConversationMemory]:
        """按关键词搜索记忆（FULLTEXT 检索）"""
        if not keywords:
            return []

        keyword_conditions = [
            ConversationMemory.keywords.like(f"%{kw}%")
            for kw in keywords
        ]

        result = await self.db.execute(
            select(ConversationMemory)
            .where(
                ConversationMemory.user_id == user_id,
                or_(*keyword_conditions),
            )
            .order_by(desc(ConversationMemory.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_session_id(
        self, session_id: str, user_id: int
    ) -> Optional[ConversationMemory]:
        result = await self.db.execute(
            select(ConversationMemory).where(
                ConversationMemory.session_id == session_id,
                ConversationMemory.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_by_session_id(
        self,
        session_id: str,
        user_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> List[ConversationMemory]:
        """获取会话下的对话历史（分页，按时间正序）"""
        result = await self.db.execute(
            select(ConversationMemory)
            .where(
                ConversationMemory.session_id == session_id,
                ConversationMemory.user_id == user_id,
            )
            .order_by(ConversationMemory.created_at.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_by_session_id(
        self, session_id: str, user_id: int
    ) -> int:
        """统计会话下的消息数量"""
        result = await self.db.execute(
            select(func.count()).where(
                ConversationMemory.session_id == session_id,
                ConversationMemory.user_id == user_id,
            )
        )
        return result.scalar() or 0

    async def delete_by_session(self, session_id: str) -> int:
        """删除会话下的所有记忆记录，返回删除行数"""
        result = await self.db.execute(
            delete(ConversationMemory).where(
                ConversationMemory.session_id == session_id
            )
        )
        return result.rowcount
