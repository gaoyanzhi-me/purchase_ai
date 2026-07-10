# backend/api/v1/chat.py

import json
import asyncio
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from loguru import logger

from backend.api.deps import get_current_user
from backend.dto.chat import ChatRequest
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

                # 给客户端一点时间处理事件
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
