# backend/api/v1/chat.py

import json
import asyncio
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse, JSONResponse
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_current_user, get_db
from backend.dto.chat import ChatRequest, ChatHistoryRequest
from backend.service.chat_service import chat_service

router = APIRouter(prefix="/chat", tags=["AI 对话"])


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user),
):
    """SSE 流式对话 — 接入 LangGraph 真实推理"""
    user_id = str(current_user["user_id"])
    tenant_id = current_user.get("tenant_id", "default")
    session_id = request.session_id or ""

    async def event_generator():
        try:
            async for event in chat_service.stream_chat(
                message=request.message,
                session_id=session_id,
                user_id=user_id,
                tenant_id=tenant_id,
                file_ids=request.file_ids or [],
                intent=request.intent or "",
            ):
                event_type = event.get("type", "message")
                event_data = {k: v for k, v in event.items() if k != "type"}

                yield {
                    "event": event_type,
                    "data": json.dumps(event_data, ensure_ascii=False),
                }

                await asyncio.sleep(0)

        except Exception as e:
            logger.error(f"Stream 异常: {e}")
            yield {
                "event": "error",
                "data": json.dumps({
                    "code": "CHAT_STREAM_ERROR",
                    "message": str(e),
                }, ensure_ascii=False),
            }

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/history")
async def chat_history(
    session_id: str = Query(..., description="会话 ID"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=50, ge=1, le=100, description="每页条数"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取指定会话的对话历史（分页，按时间正序）"""
    from backend.repository.conversation_memory_repo import ConversationMemoryRepo

    user_id = int(current_user["user_id"])
    repo = ConversationMemoryRepo(db)

    offset = (page - 1) * page_size
    memories = await repo.list_by_session_id(
        session_id=session_id,
        user_id=user_id,
        limit=page_size,
        offset=offset,
    )
    total = await repo.count_by_session_id(session_id, user_id)

    items = [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "summary": m.summary,
            "created_at": m.created_at.isoformat() if m.created_at else "",
        }
        for m in memories
    ]

    return {
        "code": 0,
        "message": "success",
        "data": {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        },
    }
