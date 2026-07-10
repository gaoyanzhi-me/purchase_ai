# backend/api/v1/chat.py

import json
from typing import AsyncGenerator
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from loguru import logger

from backend.api.deps import get_current_user
from backend.dto.chat import ChatRequest

router = APIRouter(prefix="/chat", tags=["AI 对话"])


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user),
):
    """SSE 流式对话"""
    session_id = request.session_id or f"sess_{current_user['user_id']}_{id(request)}"

    async def event_generator():
        try:
            # 通知会话已创建
            yield {
                "event": "session",
                "data": json.dumps({
                    "session_id": session_id,
                    "status": "active",
                }, ensure_ascii=False),
            }

            # 通知意图识别
            yield {
                "event": "intent",
                "data": json.dumps({
                    "intent": "unknown",
                    "confidence": 0.0,
                }, ensure_ascii=False),
            }

            # 模拟流式回复（后续接入 LangGraph 后替换）
            reply_text = f"您好！我已收到您的消息：「{request.message}」。\n\n当前系统正在开发中，AI 对话功能即将上线。"
            for i, char in enumerate(reply_text):
                yield {
                    "event": "token",
                    "data": json.dumps({
                        "content": char,
                        "index": i,
                    }, ensure_ascii=False),
                }

            yield {
                "event": "done",
                "data": json.dumps({
                    "total_tokens": len(reply_text),
                    "elapsed_ms": 100,
                }, ensure_ascii=False),
            }

        except Exception as e:
            logger.error(f"Stream 异常: {e}")
            yield {
                "event": "error",
                "data": json.dumps({
                    "code": "4001",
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
