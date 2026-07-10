# backend/api/deps.py

from typing import AsyncGenerator, Any, Dict

from fastapi import Header, Depends
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import AsyncSessionLocal
from backend.core.exceptions import AuthException
from backend.core.error_codes import ErrorCodes
from backend.core.security import decode_access_token, extract_jti
from backend.service.auth_redis_service import auth_redis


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
) -> Dict[str, Any]:
    """当前用户依赖（JWT + Redis 双重校验，注入角色权限）

    校验流程：
    1. 提取 Bearer Token
    2. Redis 验证 Token 是否有效（未被撤销）
    3. JWT 解析获取 user_id / username
    4. Redis 读取角色权限缓存（未命中则调用 Service 查 MySQL + 回写）
    """
    if not authorization.startswith("Bearer "):
        raise AuthException(ErrorCodes.TOKEN_INVALID, "无效的认证头")

    token = authorization[7:]

    # 1. Redis 验证 Token 未被撤销
    jti = extract_jti(token)
    if jti:
        # 检查黑名单（退出登录后拉黑的 token）
        if await auth_redis.is_blacklisted(jti):
            raise AuthException(ErrorCodes.TOKEN_INVALID, "Token 已失效，请重新登录")

        redis_valid = await auth_redis.validate_token(jti)
        if redis_valid is None:
            raise AuthException(ErrorCodes.TOKEN_INVALID, "Token 已失效或已被撤销")

    # 2. JWT 解析
    payload = decode_access_token(token)
    if not payload:
        raise AuthException(ErrorCodes.TOKEN_INVALID, "Token 无效或已过期")

    user_id = payload.get("user_id")
    username = payload.get("username")

    # 3. Redis 读取角色权限
    roles = await auth_redis.get_roles(user_id)
    permissions = await auth_redis.get_permissions(user_id)

    # 4. 缓存未命中 → 查 MySQL（延迟导入避免循环依赖）
    if roles is None or permissions is None:
        from backend.service.auth_service import AuthService
        async with AsyncSessionLocal() as db:
            try:
                svc = AuthService(db)
                roles, permissions = await svc.get_roles_permissions(user_id)
            finally:
                await db.close()

    return {
        "user_id": user_id,
        "username": username,
        "tenant_id": payload.get("tenant_id", "default"),
        "roles": roles or [],
        "permissions": permissions or [],
    }
