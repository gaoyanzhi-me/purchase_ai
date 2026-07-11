# backend/repository/chat_message_repo.py
"""聊天消息 (ChatMessage) 数据访问层"""

from typing import List, Optional

from sqlalchemy import select, func, desc, delete
from sqlalchemy.ext.asyncio import AsyncSession

from backend.model.chat_message import ChatMessage
from backend.repository.base import BaseRepository


class ChatMessageRepo(BaseRepository[ChatMessage]):
    """聊天消息仓库"""

    def __init__(self, db: AsyncSession):
        super().__init__(ChatMessage, db)

    async def get_by_id(self, id: str) -> Optional[ChatMessage]:
        """根据 UUID 获取消息"""
        result = await self.db.execute(
            select(ChatMessage).where(ChatMessage.id == id)
        )
        return result.scalar_one_or_none()

    async def create_message(
        self,
        session_id: str,
        role: str,
        content: str,
        result_data: Optional[dict] = None,
    ) -> ChatMessage:
        """创建一条消息"""
        message = ChatMessage(
            session_id=session_id,
            role=role,
            content=content,
            result_data=result_data,
        )
        return await self.create(message)

    async def list_by_session(
        self,
        session_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> List[ChatMessage]:
        """获取会话下的消息列表（按时间正序）"""
        result = await self.db.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_by_session(self, session_id: str) -> int:
        """统计会话下的消息数量"""
        result = await self.db.execute(
            select(func.count()).where(ChatMessage.session_id == session_id)
        )
        return result.scalar() or 0

    async def get_last_message(self, session_id: str) -> Optional[ChatMessage]:
        """获取会话的最后一条消息"""
        result = await self.db.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(desc(ChatMessage.created_at))
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def delete_by_session(self, session_id: str) -> int:
        """删除会话下的所有消息，返回删除行数"""
        result = await self.db.execute(
            delete(ChatMessage).where(ChatMessage.session_id == session_id)
        )
        return result.rowcount
