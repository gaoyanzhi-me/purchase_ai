# backend/api/deps.py

from typing import AsyncGenerator

from fastapi import Header
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import AsyncSessionLocal
from backend.core.exceptions import AuthException
from backend.core.error_codes import ErrorCodes
from backend.core.security import decode_access_token


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """数据库会话依赖"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_current_user(
    authorization: str = Header(..., description="Bearer Token"),
) -> dict:
    """当前用户依赖（JWT 校验）"""
    if not authorization.startswith("Bearer "):
        raise AuthException(ErrorCodes.TOKEN_INVALID, "无效的认证头")

    token = authorization[7:]
    payload = decode_access_token(token)
    if not payload:
        raise AuthException(ErrorCodes.TOKEN_INVALID, "Token 无效或已过期")

    return {
        "user_id": payload.get("user_id"),
        "username": payload.get("username"),
        "tenant_id": payload.get("tenant_id", "default"),
    }
