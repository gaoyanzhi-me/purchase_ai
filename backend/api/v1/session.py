# backend/api/v1/session.py
"""会话管理 API"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_db, get_current_user
from backend.core.error_codes import ErrorCodes
from backend.core.response import ApiResponse, success_response, error_response
from backend.dto.session import (
    SessionCreateRequest,
    SessionCreateResponse,
    SessionListResponse,
    SessionDeleteResponse,
)
from backend.service.session_service import SessionService

router = APIRouter(prefix="/sessions", tags=["会话管理"])


@router.post("", response_model=ApiResponse[SessionCreateResponse])
async def create_session(
    request_body: SessionCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """创建新会话"""
    service = SessionService(db)
    result = await service.create_session(current_user["user_id"], request_body)
    return success_response(data=result, message="会话创建成功")


@router.get("", response_model=ApiResponse[SessionListResponse])
async def list_sessions(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=50, ge=1, le=100, description="每页数量"),
    category: str = Query(default="", description="会话分类过滤: chat/requirement/supplier/match"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """获取用户会话列表（按最后消息时间倒序）"""
    service = SessionService(db)
    result = await service.list_sessions(
        user_id=current_user["user_id"],
        page=page,
        page_size=page_size,
        category=category or None,
    )
    return success_response(data=result)


@router.get("/{session_id}", response_model=ApiResponse)
async def get_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """获取单个会话详情"""
    service = SessionService(db)
    result = await service.get_session(session_id)
    if not result:
        return error_response(code=ErrorCodes.ORDER_NOT_FOUND, message="会话不存在")
    return success_response(data=result)


@router.patch("/{session_id}/category")
async def update_session_category(
    session_id: str,
    request_body: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """更新会话分类"""
    category = request_body.get("category", "")
    if category not in ("chat", "requirement", "supplier", "match"):
        return error_response(code=ErrorCodes.PARAM_INVALID, message="无效的会话分类")
    service = SessionService(db)
    updated = await service.update_session_category(session_id, current_user["user_id"], category)
    if not updated:
        return error_response(code=ErrorCodes.ORDER_NOT_FOUND, message="会话不存在或无权操作")
    return success_response(data={"session_id": session_id, "category": category}, message="会话分类已更新")


@router.delete("/{session_id}", response_model=ApiResponse[SessionDeleteResponse])
async def delete_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """删除会话（软删除）"""
    service = SessionService(db)
    deleted = await service.delete_session(session_id, current_user["user_id"])
    if not deleted:
        return error_response(code=ErrorCodes.ORDER_NOT_FOUND, message="会话不存在或无权操作")
    return success_response(
        data=SessionDeleteResponse(session_id=session_id, deleted=True),
        message="会话已删除",
    )
