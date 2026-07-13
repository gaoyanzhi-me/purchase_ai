# backend/api/v1/requirement.py
"""需求分析状态持久化 API"""

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_current_user, get_db
from backend.core.response import success_response
from backend.dto.requirement import (
    RequirementSaveRequest,
    RequirementStateResponse,
    RequirementHistoryItem,
    RequirementHistoryResponse,
)
from backend.model.session import ChatSession
from backend.repository.session_repo import SessionRepo

router = APIRouter(prefix="/requirement", tags=["需求分析"])


@router.post("/save")
async def save_requirement_state(
    request: RequirementSaveRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """保存/更新需求分析状态"""
    user_id = int(current_user["user_id"])
    repo = SessionRepo(db)

    # 确保会话存在，不存在则创建
    session = await repo.get_by_session_id(request.session_id)
    if not session:
        session = ChatSession(
            session_id=request.session_id,
            user_id=user_id,
            title=request.query_text[:50] if request.query_text else "需求分析",
            status="active",
        )
        repo = SessionRepo(db)
        await repo.create(session)

    # 构建状态快照
    state = {
        "stage": request.stage,
        "query_text": request.query_text,
        "analysis": request.analysis,
        "markdown_content": request.markdown_content,
        "filled_fields": request.filled_fields,
        "locked": request.locked,
        "saved_at": datetime.now().isoformat(),
    }

    await repo.update_requirement_state(request.session_id, state)
    await db.commit()

    logger.info(f"需求分析状态已保存: session={request.session_id}, stage={request.stage}")
    return success_response(
        data=RequirementStateResponse(
            session_id=request.session_id,
            **state,
        )
    )


@router.get("/{session_id}")
async def get_requirement_state(
    session_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """加载指定会话的需求分析状态"""
    repo = SessionRepo(db)
    state = await repo.get_requirement_state(session_id)

    if not state:
        return success_response(
            data=RequirementStateResponse(
                session_id=session_id,
                stage="idle",
                query_text="",
            )
        )

    return success_response(
        data=RequirementStateResponse(
            session_id=session_id,
            stage=state.get("stage", "idle"),
            query_text=state.get("query_text", ""),
            analysis=state.get("analysis"),
            markdown_content=state.get("markdown_content", ""),
            filled_fields=state.get("filled_fields", {}),
            locked=state.get("locked", False),
        )
    )


@router.get("/history/list")
async def get_requirement_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取用户的需求分析历史列表"""
    user_id = int(current_user["user_id"])
    repo = SessionRepo(db)

    offset = (page - 1) * page_size
    sessions = await repo.list_requirement_analyses(user_id, limit=page_size, offset=offset)
    total = await repo.count_requirement_analyses(user_id)

    items = []
    for s in sessions:
        state = s.requirement_state or {}
        items.append(RequirementHistoryItem(
            session_id=s.session_id,
            title=s.title or "需求分析",
            query_text=state.get("query_text", ""),
            stage=state.get("stage", "idle"),
            locked=state.get("locked", False),
            created_at=s.created_at.isoformat() if s.created_at else "",
            updated_at=s.updated_at.isoformat() if s.updated_at else "",
        ))

    return success_response(
        data=RequirementHistoryResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )
    )


@router.post("/{session_id}/lock")
async def lock_requirement(
    session_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """锁定需求分析会话（分析完成后不可再修改）"""
    repo = SessionRepo(db)
    state = await repo.get_requirement_state(session_id)

    if not state:
        return success_response(data=None, message="会话不存在")

    state["locked"] = True
    await repo.update_requirement_state(session_id, state)
    await db.commit()

    logger.info(f"需求分析会话已锁定: session={session_id}")
    return success_response(data={"locked": True}, message="已锁定")
