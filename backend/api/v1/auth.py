# backend/api/v1/auth.py

from fastapi import APIRouter, Depends, Header
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_db, get_current_user
from backend.core.exceptions import AuthException
from backend.core.response import ApiResponse, success_response, error_response
from backend.dto.auth import (
    LoginRequest,
    LoginResponse,
    TokenRefreshRequest,
    TokenRefreshResponse,
    LogoutRequest,
    UserInfoResponse,
)
from backend.service.auth_service import AuthService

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
async def logout(
    request: LogoutRequest = LogoutRequest(),
    authorization: str = Header(..., description="Bearer Token"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """用户登出

    对齐设计文档：
    1. 将 access token 加入黑名单
    2. 从 Redis 删除 access token 记录
    3. 如果提供了 refreshToken，同时撤销 refresh token
    """
    access_token = authorization[7:] if authorization.startswith("Bearer ") else ""

    try:
        service = AuthService(db)
        await service.logout_with_refresh(access_token, request.refresh_token)
        logger.info(f"用户登出 user_id={current_user.get('user_id')}")
        return success_response(message="登出成功")
    except Exception as e:
        logger.error(f"登出异常: {e}")
        return error_response(code=9001, message="系统内部错误")


@router.get("/me", response_model=ApiResponse[UserInfoResponse])
async def get_me(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """获取当前用户信息（含角色权限）"""
    try:
        service = AuthService(db)
        result = await service.get_current_user_info(current_user["user_id"])
        # 注入角色权限到响应
        result.roles = current_user.get("roles", [])
        result.permissions = current_user.get("permissions", [])
        return success_response(data=result)
    except AuthException as e:
        return error_response(code=e.error_code, message=e.message)
