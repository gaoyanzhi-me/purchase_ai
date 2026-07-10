# backend/api/v1/auth.py

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.api.deps import get_db, get_current_user
from backend.service.auth_service import AuthService
from backend.dto.auth import (
    LoginRequest,
    LoginResponse,
    TokenRefreshRequest,
    TokenRefreshResponse,
    UserInfoResponse,
)
from backend.dto.common import ApiResponse
from backend.core.exceptions import AuthException
from backend.core.response import success_response, error_response

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", response_model=ApiResponse[LoginResponse])
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    """用户登录"""
    try:
        service = AuthService(db)
        result = await service.login(request)
        return success_response(data=result, message="登录成功")
    except AuthException as e:
        logger.warning(f"登录业务异常: [{e.error_code}] {e.message}")
        return error_response(code=e.error_code, message=e.message)
    except Exception as e:
        logger.error(f"登录未知异常: {e}")
        return error_response(code=9001, message="系统内部错误")


@router.post("/refresh", response_model=ApiResponse[TokenRefreshResponse])
async def refresh_token(
    request: TokenRefreshRequest,
    db: AsyncSession = Depends(get_db),
):
    """刷新 Token"""
    try:
        service = AuthService(db)
        result = await service.refresh_token(request.refresh_token)
        return success_response(data=result, message="Token 刷新成功")
    except AuthException as e:
        return error_response(code=e.error_code, message=e.message)
    except Exception as e:
        logger.error(f"刷新 Token 异常: {e}")
        return error_response(code=9001, message="系统内部错误")


@router.post("/logout", response_model=ApiResponse)
async def logout(current_user: dict = Depends(get_current_user)):
    """用户登出"""
    logger.info(f"用户登出 user_id={current_user.get('user_id')}")
    return success_response(message="登出成功")


@router.get("/me", response_model=ApiResponse[UserInfoResponse])
async def get_me(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """获取当前用户信息"""
    try:
        service = AuthService(db)
        result = await service.get_current_user_info(current_user["user_id"])
        return success_response(data=result)
    except AuthException as e:
        return error_response(code=e.error_code, message=e.message)
