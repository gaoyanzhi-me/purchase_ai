# backend/service/auth_service.py

from datetime import datetime, timezone
from typing import Optional, List

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.error_codes import ErrorCodes
from backend.core.exceptions import AuthException
from backend.core.security import (
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
    extract_jti,
)
from backend.dto.auth import (
    LoginRequest,
    LoginResponse,
    UserInfoItem,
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
        """用户登录

        流程：
        1. 检查登录失败次数（防暴力破解）
        2. 查询用户 → 验证密码 → 检查状态
        3. 生成 Token → 写入 Redis → 缓存角色权限
        4. 更新登录时间 → 记录日志
        """
        # 0. 防暴力破解检查
        if await auth_redis.is_login_locked(request.username):
            logger.warning(f"登录被临时锁定 username={request.username}")
            raise AuthException(
                ErrorCodes.LOGIN_LOCKED,
                "登录失败次数过多，请 15 分钟后再试",
            )

        # 1. 查询用户
        user: Optional[User] = await self.user_repo.get_by_username(request.username)
        if not user:
            logger.warning(f"登录失败：用户不存在 username={request.username}")
            await auth_redis.increment_login_fail(request.username)
            raise AuthException(ErrorCodes.INVALID_CREDENTIALS, "用户名或密码错误")

        # 2. 验证密码
        if not verify_password(request.password, user.hashed_password):
            logger.warning(f"登录失败：密码错误 user_id={user.id}")
            fail_count = await auth_redis.increment_login_fail(request.username)
            await self._log_login(user.id, request.ip_address, status=0, fail_reason="密码错误")
            if fail_count >= auth_redis.LOGIN_FAIL_MAX - 1:
                raise AuthException(
                    ErrorCodes.LOGIN_LOCKED,
                    "登录失败次数过多，请 15 分钟后再试",
                )
            raise AuthException(ErrorCodes.INVALID_CREDENTIALS, "用户名或密码错误")

        # 3. 检查状态
        if not user.is_active:
            raise AuthException(ErrorCodes.USER_DISABLED, "用户已被禁用，请联系管理员")

        # 4. 生成 Token（带 jti）
        access_token, access_jti = create_access_token(user.id, user.username)
        refresh_token, refresh_jti = create_refresh_token(user.id, user.username)

        # 5. Token 写入 Redis（关键操作：失败则登录失败）
        if not await auth_redis.store_access_token(access_jti, user.id):
            logger.error(f"Redis 存储 Access Token 失败 user_id={user.id}")
            raise AuthException(ErrorCodes.SYSTEM_ERROR, "认证服务暂不可用，请稍后重试")
        if not await auth_redis.store_refresh_token(refresh_jti, user.id):
            await auth_redis.delete_token(access_jti)  # 回滚已写入的 access token
            logger.error(f"Redis 存储 Refresh Token 失败 user_id={user.id}")
            raise AuthException(ErrorCodes.SYSTEM_ERROR, "认证服务暂不可用，请稍后重试")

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

        # 7. 登录成功 → 清除失败计数
        await auth_redis.reset_login_fail(request.username)

        # 8. 更新最后登录时间
        await self.user_repo.update_last_login(user.id)

        # 9. 记录成功日志
        await self._log_login(user.id, request.ip_address, status=1)

        # 10. 提交事务
        await self.db.commit()

        primary_role = roles[0] if roles else "default"

        logger.info(f"用户登录成功 user_id={user.id} username={user.username} "
                    f"roles={roles} perms={len(permissions)}")

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="Bearer",
            expires_in=settings.jwt_access_token_expire_minutes * 60,
            user_info=UserInfoItem(
                user_id=user.id,
                username=user.username,
                role=primary_role,
            ),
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

        # 4. 签发新 Token（旧 refresh token 的 jti 会被删除，实现轮转）
        new_access_token, new_access_jti = create_access_token(user_id, username)
        new_refresh_token, new_refresh_jti = create_refresh_token(user_id, username)

        # 5. 撤销旧 Token → 写入新 Token 到 Redis
        if old_jti:
            await auth_redis.delete_refresh_token(old_jti)
        if not await auth_redis.store_access_token(new_access_jti, user_id):
            logger.error(f"Redis 存储新 Access Token 失败 user_id={user_id}")
            raise AuthException(ErrorCodes.SYSTEM_ERROR, "认证服务暂不可用，请稍后重试")
        if not await auth_redis.store_refresh_token(new_refresh_jti, user_id):
            await auth_redis.delete_token(new_access_jti)
            logger.error(f"Redis 存储新 Refresh Token 失败 user_id={user_id}")
            raise AuthException(ErrorCodes.SYSTEM_ERROR, "认证服务暂不可用，请稍后重试")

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
        """用户登出 — 撤销 Token + 加入黑名单

        1. 解析 access token 获取 jti 和过期时间
        2. 从 Redis 删除 access token 记录
        3. 将 access token 加入黑名单（有效期 = 剩余有效时间）
        4. 同时撤销关联的 refresh token（如有）
        """
        payload = decode_access_token(access_token)
        jti = extract_jti(access_token)

        if jti:
            # 删除 Redis 中的 token 记录
            await auth_redis.delete_token(jti)

            # 计算剩余有效时间并加入黑名单
            if payload and "exp" in payload:
                exp_timestamp = payload["exp"]
                now_ts = datetime.now(timezone.utc).timestamp()
                remaining_ttl = int(exp_timestamp - now_ts)
                await auth_redis.blacklist_access_token(jti, remaining_ttl)

            user_id = payload.get("user_id") if payload else None
            logger.info(f"用户登出 user_id={user_id} jti={jti[:16] if jti else 'N/A'}... "
                       f"剩余TTL={remaining_ttl if 'remaining_ttl' in dir() else 'N/A'}s")
        else:
            logger.warning("登出时无法提取 jti，跳过黑名单")

    async def logout_with_refresh(self, access_token: str, refresh_token_str: Optional[str] = None) -> None:
        """用户登出 — 同时撤销 access token 和 refresh token

        对齐设计文档：同时处理 access token 和 refresh token 的撤销
        """
        # 1. 撤销 access token
        await self.logout(access_token)

        # 2. 撤销 refresh token（如果提供了）
        if refresh_token_str:
            refresh_jti = extract_jti(refresh_token_str)
            if refresh_jti:
                await auth_redis.delete_refresh_token(refresh_jti)
                logger.info(f"Refresh Token 已撤销 jti={refresh_jti[:16]}...")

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
