# backend/graph/memory/memory_manager.py

import json
from typing import List, Dict, Any
from datetime import datetime
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.repository.conversation_memory_repo import ConversationMemoryRepo
from backend.model.conversation_memory import ConversationMemory


class GraphMemoryManager:
    """Graph 记忆管理器

    负责:
    1. 对话结束时提取摘要和关键词
    2. 存储记忆到 MySQL conversation_memory 表
    3. 根据关键词检索最近记忆
    """

    def __init__(self, db: AsyncSession):
        self.repo = ConversationMemoryRepo(ConversationMemory, db)
        self.db = db

    async def get_recent_context(
        self, user_id: int, limit: int = 5
    ) -> List[Dict[str, Any]]:
        """获取用户最近 N 条记忆"""
        memories = await self.repo.get_recent_by_user(user_id, limit)
        return [
            {
                "session_id": m.session_id,
                "summary": m.summary,
                "keywords": m.keywords,
                "created_at": m.created_at.isoformat() if m.created_at else "",
            }
            for m in memories
        ]

    async def save_memory(
        self,
        session_id: str,
        user_id: int,
        summary: str,
        keywords: str,
    ) -> None:
        """保存对话记忆"""
        memory = ConversationMemory(
            session_id=session_id,
            user_id=user_id,
            summary=summary,
            keywords=keywords,
        )
        await self.repo.create(memory)
        await self.db.commit()
        logger.info(f"记忆已保存: session_id={session_id}, keywords={keywords}")
