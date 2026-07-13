# backend/service/chat_service.py

import json
import os
import uuid
from typing import AsyncGenerator, Dict, Any, List

from loguru import logger

from backend.core.database import AsyncSessionLocal
from backend.core.error_codes import ErrorCodes
from backend.core.exceptions import ValidationException
from backend.graph.memory.memory_manager import GraphMemoryManager
from backend.model.conversation_memory import ConversationMemory
from backend.repository.conversation_memory_repo import ConversationMemoryRepo
from backend.repository.session_repo import SessionRepo
from backend.service.graph_service import graph_service
from backend.settings import settings


class ChatService:
    """对话编排服务

    职责：
    - 会话管理（创建/恢复）
    - 消息预处理
    - 调用 GraphService 执行
    - 保存对话记忆
    """

    def __init__(self):
        self._graph_service = graph_service

    def create_session_id(self) -> str:
        """生成新的会话 ID"""
        return f"sess_{uuid.uuid4().hex[:16]}"

    async def stream_chat(
        self,
        message: str,
        session_id: str = "",
        user_id: str = "",
        tenant_id: str = "default",
        file_ids: List[str] = None,
        intent: str = "",
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """流式对话入口

        Args:
            message: 用户消息文本
            session_id: 会话 ID，为空则新建
            user_id: 用户 ID
            tenant_id: 租户 ID
            file_ids: 已上传文件的 ID 列表（文件已存于 upload_dir）
            intent: 指定意图（可选）

        Yields:
            结构化事件字典
        """
        # 1. 会话管理
        if not session_id:
            session_id = self.create_session_id()
            logger.info(f"创建新会话: session_id={session_id}")

        # 2. 消息校验
        message = message.strip()
        if not message:
            raise ValidationException(ErrorCodes.PARAM_INVALID, "消息不能为空")
        if len(message) > 10000:
            raise ValidationException(ErrorCodes.PARAM_INVALID, "消息长度不能超过 10000 字符")

        # 3. 构建业务上下文（文件路径 + 指定意图 + 最近记忆）
        business_context = {}
        if file_ids:
            file_paths = self._resolve_file_ids(file_ids)
            if file_paths:
                business_context.update(file_paths)
                # 文件类型标记，供意图识别使用
                business_context["has_po"] = "po_file_path" in file_paths
                business_context["has_receipt"] = "receipt_file_path" in file_paths
                business_context["has_invoice"] = "invoice_file_path" in file_paths
        if intent:
            business_context["intent"] = intent

        # 3.5 加载最近对话记忆（对话开头取最近 5 条）
        recent_memories = await self._load_recent_memories(user_id)
        if recent_memories:
            business_context["recent_memories"] = recent_memories
            logger.debug(
                f"加载最近记忆: user_id={user_id}, count={len(recent_memories)}"
            )

        logger.info(
            f"对话开始: session_id={session_id}, user_id={user_id}, "
            f"message_len={len(message)}, files={len(file_ids or [])}, "
            f"intent={intent or 'auto'}, memories={len(recent_memories)}"
        )

        # 4. 执行图流式调用
        async for event in self._graph_service.execute_stream(
            user_input=message,
            session_id=session_id,
            user_id=user_id,
            tenant_id=tenant_id,
            business_context=business_context,
        ):
            if "session_id" not in event:
                event["session_id"] = session_id
            yield event

        # 5. 保存记忆（用户消息 + AI 回复摘要）
        try:
            await self._save_memory(
                session_id=session_id,
                user_id=user_id,
                user_message=message,
            )
            # 更新会话元数据
            await self._update_session_meta(session_id, message)
        except Exception as e:
            logger.warning(f"对话记忆保存失败（非致命）: {e}")

        logger.info(f"对话结束: session_id={session_id}")

    def _resolve_file_ids(self, file_ids: List[str]) -> Dict[str, str]:
        """根据 file_id 构建文件路径映射

        文件已上传到 MinIO，路径格式为 YYYY/MM/DD/{file_id}{ext}。
        通过文件上传时返回的 file_path 来确定文档类型和路径。

        Returns:
            {"po_file_path": "2026/07/10/abc.pdf", ...}
        """
        # file_path 由上传 API 返回并保存在前端，格式为 MinIO 对象路径
        # 这里简化处理：通过 file_id 无法直接反查路径，
        # 前端应传递完整的 file_path 而非 file_id
        # 作为过渡方案：尝试在 upload_dir 中查找
        result = {}
        for fid in file_ids:
            # file_id 可能直接就是 MinIO 对象路径
            # 如果包含 '/'，说明已经是完整路径
            if "/" in fid:
                # 已经是 MinIO 对象路径，直接使用
                name_lower = fid.lower()
                if any(kw in name_lower for kw in ["发票", "invoice", "inv"]):
                    result["invoice_file_path"] = fid
                elif any(kw in name_lower for kw in ["入库", "收货", "receipt", "rec", "仓"]):
                    result["receipt_file_path"] = fid
                elif any(kw in name_lower for kw in ["订单", "采购", "order", "po", "purchase"]):
                    result["po_file_path"] = fid
                else:
                    # 未知类型，轮询分配
                    for key in ["po_file_path", "receipt_file_path", "invoice_file_path"]:
                        if key not in result:
                            result[key] = fid
                            break
            else:
                # 纯 file_id，尝试在本地 upload_dir 查找（过渡方案）
                if os.path.isdir(settings.upload_dir):
                    for filename in os.listdir(settings.upload_dir):
                        if filename.startswith(fid):
                            filepath = os.path.join(settings.upload_dir, filename)
                            name_lower = filename.lower()

                            if any(kw in name_lower for kw in ["发票", "invoice", "inv"]):
                                result["invoice_file_path"] = filepath
                            elif any(kw in name_lower for kw in ["入库", "收货", "receipt", "rec", "仓"]):
                                result["receipt_file_path"] = filepath
                            elif any(kw in name_lower for kw in ["订单", "采购", "order", "po", "purchase"]):
                                result["po_file_path"] = filepath
                            else:
                                for key in ["po_file_path", "receipt_file_path", "invoice_file_path"]:
                                    if key not in result:
                                        result[key] = filepath
                                        break
                            break

        logger.debug(f"File 映射: {result}")
        return result

    async def _save_memory(
        self,
        session_id: str,
        user_id: str,
        user_message: str,
    ) -> None:
        """保存对话记忆到数据库（异步非阻塞）"""
        try:
            async with AsyncSessionLocal() as db:
                repo = ConversationMemoryRepo(db)
                memory = ConversationMemory(
                    session_id=session_id,
                    user_id=int(user_id) if user_id.isdigit() else 0,
                    summary=user_message[:200],
                    keywords=json.dumps(self._extract_keywords(user_message), ensure_ascii=False),
                )
                await repo.create(memory)
                await db.commit()
                logger.debug(f"对话记忆已保存: session_id={session_id}")
        except Exception as e:
            logger.warning(f"对话记忆保存异常: {e}")

    def _extract_keywords(self, text: str) -> list:
        """简单关键词提取"""
        keywords = []
        keyword_list = [
            "采购", "需求", "供应商", "评估", "三单匹配", "发票",
            "订单", "合同", "预算", "库存", "报价", "交付",
        ]
        for kw in keyword_list:
            if kw in text:
                keywords.append(kw)
        return keywords[:5]

    async def _load_recent_memories(
        self, user_id: str, limit: int = 5
    ) -> list[dict]:
        """加载用户最近 N 条对话记忆（用作对话上下文）

        Args:
            user_id: 用户 ID 字符串
            limit: 最大返回条数

        Returns:
            [{"session_id": str, "summary": str, "keywords": str, "created_at": str}, ...]
        """
        if not user_id or not user_id.isdigit():
            return []

        try:
            async with AsyncSessionLocal() as db:
                manager = GraphMemoryManager(db)
                return await manager.get_recent_context(
                    user_id=int(user_id), limit=limit
                )
        except Exception as e:
            logger.warning(f"加载最近记忆失败（非致命）: {e}")
            return []

    async def _update_session_meta(self, session_id: str, message: str) -> None:
        """更新会话元数据（消息数 + 最后消息 + 活跃时间）"""
        try:
            async with AsyncSessionLocal() as db:
                repo = SessionRepo(db)
                await repo.update_last_message(session_id, message, 1)
                await db.commit()
        except Exception as e:
            logger.warning(f"会话元数据更新失败: {e}")


# 全局单例
chat_service = ChatService()
