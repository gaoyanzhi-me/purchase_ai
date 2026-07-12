# backend/service/session_service.py
"""会话管理服务"""

import uuid
from typing import Optional

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.dto.session import (
    SessionCreateRequest,
    SessionCreateResponse,
    SessionItem,
    SessionListResponse,
)
from backend.model.session import ChatSession
from backend.repository.session_repo import SessionRepo
from backend.repository.chat_message_repo import ChatMessageRepo
from backend.repository.conversation_memory_repo import ConversationMemoryRepo


class SessionService:
    """会话管理服务"""

    def __init__(self, db: AsyncSession):
        self.session_repo = SessionRepo(db)
        self.db = db

    async def create_session(
        self,
        user_id: int,
        request: SessionCreateRequest,
    ) -> SessionCreateResponse:
        """创建新会话"""
        from datetime import datetime
        session_id = str(uuid.uuid4())
        title = request.title or "新对话"
        now = datetime.now()

        chat_session = ChatSession(
            session_id=session_id,
            user_id=user_id,
            title=title,
            status="active",
            category=request.category or "chat",
            last_message_at=now,
        )
        await self.session_repo.create(chat_session)
        await self.db.commit()

        logger.info(f"会话创建成功: session_id={session_id}, user_id={user_id}, category={chat_session.category}")
        return SessionCreateResponse(
            session_id=session_id,
            title=title,
            category=chat_session.category,
            created_at=chat_session.created_at,
        )

    async def list_sessions(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 50,
        category: Optional[str] = None,
    ) -> SessionListResponse:
        """获取用户会话列表"""
        offset = (page - 1) * page_size
        sessions = await self.session_repo.list_by_user(
            user_id=user_id,
            category=category,
            limit=page_size,
            offset=offset,
        )
        total = await self.session_repo.count_by_user(user_id=user_id, category=category)

        items = [
            SessionItem(
                session_id=s.session_id,
                title=s.title,
                category=s.category,
                status=s.status,
                message_count=s.message_count,
                last_message=s.last_message,
                last_message_at=s.last_message_at,
                created_at=s.created_at,
                updated_at=s.updated_at,
                requirement_state=s.requirement_state,
            )
            for s in sessions
        ]

        return SessionListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_session(self, session_id: str) -> Optional[SessionItem]:
        """获取单个会话详情"""
        session = await self.session_repo.get_by_session_id(session_id)
        if not session:
            return None

        return SessionItem(
            session_id=session.session_id,
            title=session.title,
            category=session.category,
            status=session.status,
            message_count=session.message_count,
            last_message=session.last_message,
            last_message_at=session.last_message_at,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )

    async def update_session_category(self, session_id: str, user_id: int, category: str) -> bool:
        """更新会话分类"""
        session = await self.session_repo.get_by_session_id(session_id)
        if not session:
            return False
        if session.user_id != user_id:
            logger.warning(
                f"会话更新被拒绝（用户不匹配）: session_id={session_id}, "
                f"owner={session.user_id}, requester={user_id}"
            )
            return False

        session.category = category
        await self.db.commit()
        logger.info(f"会话分类已更新: session_id={session_id}, category={category}")
        return True

    async def delete_session(self, session_id: str, user_id: int) -> bool:
        """删除会话（软删除 + 清理关联消息、记忆和匹配记录，校验归属）"""
        session = await self.session_repo.get_by_session_id(session_id)
        if not session:
            return False
        if session.user_id != user_id:
            logger.warning(
                f"会话删除被拒绝（用户不匹配）: session_id={session_id}, "
                f"owner={session.user_id}, requester={user_id}"
            )
            return False

        # 删除关联的 ChatMessage 记录
        msg_repo = ChatMessageRepo(self.db)
        msg_count = await msg_repo.delete_by_session(session_id)
        if msg_count > 0:
            logger.info(f"已删除 {msg_count} 条消息: session_id={session_id}")

        # 删除关联的 ConversationMemory 记录
        mem_repo = ConversationMemoryRepo(self.db)
        mem_count = await mem_repo.delete_by_session(session_id)
        if mem_count > 0:
            logger.info(f"已删除 {mem_count} 条记忆: session_id={session_id}")

        # 删除关联的三单匹配记录和 MinIO 文件
        try:
            from backend.service.match_service import match_service
            match_count = await match_service.delete_session_data(self.db, session_id)
            if match_count > 0:
                logger.info(f"已删除 {match_count} 条匹配记录: session_id={session_id}")
        except Exception as e:
            logger.warning(f"删除匹配记录失败: {e}")

        # 软删除会话
        await self.session_repo.delete(session_id)
        await self.db.commit()
        logger.info(f"会话已删除: session_id={session_id}")
        return True
