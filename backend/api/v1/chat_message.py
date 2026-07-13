# backend/api/v1/chat_message.py
"""消息持久化 API"""

from fastapi import APIRouter, Depends, Query
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_current_user, get_db
from backend.core.response import success_response
from backend.dto.chat_message import (
    MessageSaveRequest,
    MessageItem,
    MessageListResponse,
)
from backend.repository.chat_message_repo import ChatMessageRepo
from backend.repository.session_repo import SessionRepo

router = APIRouter(prefix="/messages", tags=["消息管理"])


@router.put("/{message_id}")
async def update_message(
    message_id: str,
    request: MessageSaveRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """更新一条消息"""
    repo = ChatMessageRepo(db)
    message = await repo.get_by_id(message_id)
    if not message:
        return success_response(data=None, message="消息不存在")

    # 更新字段（content 用 is not None 判断，避免空字符串被跳过）
    if request.content is not None:
        message.content = request.content
    if request.result_data is not None:
        message.result_data = request.result_data
    await db.commit()
    await db.refresh(message)

    return success_response(
        data=MessageItem(
            id=message.id,
            session_id=message.session_id,
            role=message.role,
            content=message.content,
            result_data=message.result_data,
            created_at=message.created_at.isoformat() if message.created_at else "",
        ),
        message="消息更新成功",
    )


@router.post("")
async def save_message(
    request: MessageSaveRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """保存一条消息"""
    repo = ChatMessageRepo(db)
    message = await repo.create_message(
        session_id=request.session_id,
        role=request.role,
        content=request.content,
        result_data=request.result_data,
    )

    # 更新会话的最后消息时间和消息计数
    session_repo = SessionRepo(db)
    await session_repo.update_last_message(
        session_id=request.session_id,
        message=request.content,
        message_count_delta=1,
    )

    await db.commit()

    logger.debug(f"消息已保存: session={request.session_id}, role={request.role}")
    return success_response(
        data=MessageItem(
            id=message.id,
            session_id=message.session_id,
            role=message.role,
            content=message.content,
            result_data=message.result_data,
            created_at=message.created_at.isoformat() if message.created_at else "",
        ),
        message="消息保存成功",
    )


@router.get("/{session_id}")
async def get_messages(
    session_id: str,
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=50, ge=1, le=200, description="每页条数"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取会话的消息列表（分页，按时间正序）"""
    repo = ChatMessageRepo(db)

    offset = (page - 1) * page_size
    messages = await repo.list_by_session(
        session_id=session_id,
        limit=page_size,
        offset=offset,
    )
    total = await repo.count_by_session(session_id)

    items = [
        MessageItem(
            id=m.id,
            session_id=m.session_id,
            role=m.role,
            content=m.content,
            result_data=m.result_data,
            created_at=m.created_at.isoformat() if m.created_at else "",
        )
        for m in messages
    ]

    return success_response(
        data=MessageListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )
    )
