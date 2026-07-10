# backend/service/auth_service.py

from datetime import datetime
from typing import Optional, List

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.exceptions import AuthException
from backend.core.error_codes import ErrorCodes
from backend.core.security import (
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    extract_jti,
)
from backend.dto.auth import (
    LoginRequest,
    LoginResponse,
    TokenRefreshResponse,
    UserInfoResponse,
)
from backend.model.login_log import LoginLog
from backend.model.user import User
from backend.repository.login_log_repo import LoginLogRepo
from backend.repository.user_repo import UserRepo
from backend.service.auth_redis_service import auth_redis
from backend.settings import settings


class AuthService:
    """认证服务"""

    def __init__(self, db: AsyncSession):
        self.user_repo = UserRepo(db)
        self.login_log_repo = LoginLogRepo(db)
        self.db = db

    async def login(self, request: LoginRequest) -> LoginResponse:
        """用户登录"""
        # 1. 查询用户
        user: Optional[User] = await self.user_repo.get_by_username(request.username)
        if not user:
            logger.warning(f"登录失败：用户不存在 username={request.username}")
            raise AuthException(ErrorCodes.INVALID_CREDENTIALS, "用户名或密码错误")

        # 2. 验证密码
        if not verify_password(request.password, user.hashed_password):
            logger.warning(f"登录失败：密码错误 user_id={user.id}")
            await self._log_login(user.id, request.ip_address, status=0, fail_reason="密码错误")
            raise AuthException(ErrorCodes.INVALID_CREDENTIALS, "用户名或密码错误")

        # 3. 检查状态
        if not user.is_active:
            raise AuthException(ErrorCodes.USER_DISABLED, "用户已被禁用，请联系管理员")

        # 4. 生成 Token（带 jti）
        access_token, access_jti = create_access_token(user.id, user.username)
        refresh_token, refresh_jti = create_refresh_token(user.id, user.username)

        # 5. Token 写入 Redis
        await auth_redis.store_access_token(access_jti, user.id)
        await auth_redis.store_refresh_token(refresh_jti, user.id)

        # 6. 查角色权限 → 写入 Redis 缓存
        roles = await self.user_repo.get_user_roles(user.id)
        permissions = await self.user_repo.get_user_permissions(user.id)
        await auth_redis.cache_roles(user.id, roles)
        await auth_redis.cache_permissions(user.id, permissions)
        await auth_redis.cache_user_info(user.id, {
            "user_id": user.id,
            "username": user.username,
            "email": user.email,
            "phone": user.phone,
            "avatar": user.avatar,
            "is_active": user.is_active,
        })

        # 7. 更新最后登录时间
        await self.user_repo.update_last_login(user.id)

        # 8. 记录成功日志
        await self._log_login(user.id, request.ip_address, status=1)

        # 9. 提交事务
        await self.db.commit()

        logger.info(f"用户登录成功 user_id={user.id} username={user.username} "
                    f"roles={roles} perms={len(permissions)}")

        return LoginResponse(
            user_id=user.id,
            username=user.username,
            email=user.email,
            avatar=user.avatar,
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="Bearer",
            expires_in=settings.jwt_access_token_expire_minutes * 60,
        )

    async def refresh_token(self, refresh_token_str: str) -> TokenRefreshResponse:
        """刷新 Token（Redis 验证 + 旧 Token 撤销 + 新 Token 签发）"""
        # 1. 解析 Refresh Token
        payload = decode_refresh_token(refresh_token_str)
        if not payload:
            raise AuthException(ErrorCodes.TOKEN_INVALID, "Refresh Token 无效或已过期")

        user_id = payload.get("user_id")
        username = payload.get("username")
        old_jti = payload.get("jti")

        # 2. Redis 验证 Refresh Token 是否已被撤销
        if old_jti:
            redis_user_id = await auth_redis.validate_refresh_token(old_jti)
            if redis_user_id is None:
                raise AuthException(ErrorCodes.TOKEN_INVALID, "Refresh Token 已被撤销")

        # 3. 校验用户是否存在且启用
        user = await self.user_repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise AuthException(ErrorCodes.USER_DISABLED, "用户不存在或已被禁用")

        # 4. 签发新 Token
        new_access_token, new_access_jti = create_access_token(user_id, username)
        new_refresh_token, new_refresh_jti = create_refresh_token(user_id, username)

        # 5. 撤销旧 Token → 写入新 Token 到 Redis
        if old_jti:
            await auth_redis.delete_refresh_token(old_jti)
        await auth_redis.store_access_token(new_access_jti, user_id)
        await auth_redis.store_refresh_token(new_refresh_jti, user_id)

        # 6. 刷新角色权限缓存
        roles = await self.user_repo.get_user_roles(user_id)
        permissions = await self.user_repo.get_user_permissions(user_id)
        await auth_redis.cache_roles(user_id, roles)
        await auth_redis.cache_permissions(user_id, permissions)

        logger.info(f"Token 刷新成功 user_id={user_id}")

        return TokenRefreshResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="Bearer",
            expires_in=settings.jwt_access_token_expire_minutes * 60,
        )

    async def get_current_user_info(self, user_id: int) -> UserInfoResponse:
        """获取当前用户信息"""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise AuthException(ErrorCodes.USER_NOT_FOUND, "用户不存在")

        return UserInfoResponse(
            user_id=user.id,
            username=user.username,
            email=user.email,
            phone=user.phone,
            avatar=user.avatar,
            is_active=user.is_active,
            last_login_at=user.last_login_at,
            created_at=user.created_at,
        )

    async def logout(self, access_token: str) -> None:
        """用户登出 — 从 Redis 撤销 Access Token"""
        jti = extract_jti(access_token)
        if jti:
            await auth_redis.delete_token(jti)
            logger.info(f"Token 已撤销 jti={jti[:16]}...")
        else:
            logger.warning("登出时无法提取 jti，跳过 Redis 删除")

    async def get_roles_permissions(
        self, user_id: int,
    ) -> tuple[List[str], List[str]]:
        """获取用户角色和权限（Redis 缓存优先）"""
        # 1. 尝试 Redis 缓存
        roles = await auth_redis.get_roles(user_id)
        perms = await auth_redis.get_permissions(user_id)
        if roles is not None and perms is not None:
            return roles, perms

        # 2. 缓存未命中 → 查 MySQL
        roles = await self.user_repo.get_user_roles(user_id)
        perms = await self.user_repo.get_user_permissions(user_id)

        # 3. 回写 Redis
        await auth_redis.cache_roles(user_id, roles)
        await auth_redis.cache_permissions(user_id, perms)

        return roles, perms

    async def _log_login(
        self,
        user_id: int,
        ip_address: str,
        status: int,
        fail_reason: Optional[str] = None,
    ) -> None:
        """记录登录日志（内部方法）"""
        login_log = LoginLog(
            user_id=user_id,
            login_at=datetime.now(),
            ip_address=ip_address,
            status=status,
            fail_reason=fail_reason,
        )
        await self.login_log_repo.create(login_log)
