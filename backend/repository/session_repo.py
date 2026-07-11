# backend/repository/session_repo.py
"""会话 (ChatSession) 数据访问层"""

from datetime import datetime
from typing import Optional, List

from sqlalchemy import select, update, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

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
        category: Optional[str] = None,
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
        if category:
            conditions.append(ChatSession.category == category)

        stmt = (
            select(ChatSession)
            .where(*conditions)
            .order_by(desc(ChatSession.last_message_at), desc(ChatSession.id))
            .offset(offset)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def count_by_user(self, user_id: int, status: Optional[str] = None, category: Optional[str] = None) -> int:
        """统计用户会话数"""
        conditions = [
            ChatSession.user_id == user_id,
            ChatSession.is_deleted == False,
        ]
        if status:
            conditions.append(ChatSession.status == status)
        if category:
            conditions.append(ChatSession.category == category)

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

    # ── 需求分析状态 ──────────────────────────────────────

    async def update_requirement_state(self, session_id: str, state: dict) -> bool:
        """保存/更新需求分析状态快照"""
        stmt = (
            update(ChatSession)
            .where(ChatSession.session_id == session_id)
            .values(requirement_state=state)
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0

    async def get_requirement_state(self, session_id: str) -> Optional[dict]:
        """获取需求分析状态快照"""
        session = await self.get_by_session_id(session_id)
        return session.requirement_state if session else None

    async def list_requirement_analyses(
        self, user_id: int, limit: int = 20, offset: int = 0
    ) -> List[ChatSession]:
        """查询有需求分析历史的会话（按更新时间倒序）"""
        stmt = (
            select(ChatSession)
            .where(
                ChatSession.user_id == user_id,
                ChatSession.is_deleted == False,
                ChatSession.requirement_state.isnot(None),
            )
            .order_by(desc(ChatSession.updated_at), desc(ChatSession.id))
            .offset(offset)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def count_requirement_analyses(self, user_id: int) -> int:
        """统计用户需求分析历史数量"""
        stmt = (
            select(func.count())
            .where(
                ChatSession.user_id == user_id,
                ChatSession.is_deleted == False,
                ChatSession.requirement_state.isnot(None),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0
