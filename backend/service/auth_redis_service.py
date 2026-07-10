# backend/service/auth_redis_service.py
"""认证/鉴权 Redis 缓存层

Redis 存储结构:
  auth:token:{jti}          → user_id  (TTL = access_token 过期时间)
  auth:refresh:{jti}         → user_id  (TTL = refresh_token 过期时间)
  auth:user:{user_id}:roles  → ["ROLE_ADMIN", ...]  (TTL = 3600s)
  auth:user:{user_id}:perms  → ["auth:login", ...]  (TTL = 3600s)
  auth:user:{user_id}:info   → {user_id, username, ...}  (TTL = 3600s)

安全防护:
  login_fail:{username}      → 失败次数  (TTL = 900s，防暴力破解)
  blacklist:{jti}            → 1          (TTL = accessToken 剩余有效期，退出时拉黑)
"""

import json
from typing import Optional, List, Dict, Any

from loguru import logger

from backend.core.redis import get_redis
from backend.settings import settings


class AuthRedisService:
    """认证相关 Redis 操作"""

    # TTL 常量
    USER_CACHE_TTL = 3600  # 角色/权限/用户信息缓存 1 小时
    LOGIN_FAIL_TTL = 900  # 登录失败计数 TTL 15 分钟
    LOGIN_FAIL_MAX = 5  # 最大失败次数，超过则临时锁定

    # ── 获取 Redis 连接 ─────────────────────────────────────
    @staticmethod
    async def _redis():
        """懒加载获取 Redis 客户端"""
        return await get_redis()

    # ── Key 生成 ─────────────────────────────────────────────

    @staticmethod
    def _token_key(jti: str) -> str:
        return f"auth:token:{jti}"

    @staticmethod
    def _refresh_key(jti: str) -> str:
        return f"auth:refresh:{jti}"

    @staticmethod
    def _roles_key(user_id: int) -> str:
        return f"auth:user:{user_id}:roles"

    @staticmethod
    def _perms_key(user_id: int) -> str:
        return f"auth:user:{user_id}:perms"

    @staticmethod
    def _info_key(user_id: int) -> str:
        return f"auth:user:{user_id}:info"

    @staticmethod
    def _login_fail_key(username: str) -> str:
        return f"login_fail:{username}"

    @staticmethod
    def _blacklist_key(jti: str) -> str:
        return f"blacklist:{jti}"

    # ── Token 操作 ────────────────────────────────────────────

    async def store_access_token(self, jti: str, user_id: int) -> bool:
        """存储 Access Token → Redis"""
        try:
            key = self._token_key(jti)
            ttl = settings.jwt_access_token_expire_minutes * 60
            r = await self._redis()
            await r.set(key, str(user_id), ex=ttl)
            logger.debug(f"Redis SET {key} (TTL={ttl}s)")
            return True
        except Exception as e:
            logger.warning(f"Redis 存储 Access Token 失败: {e}")
            return False

    async def store_refresh_token(self, jti: str, user_id: int) -> bool:
        """存储 Refresh Token → Redis"""
        try:
            key = self._refresh_key(jti)
            ttl = settings.jwt_refresh_token_expire_days * 86400
            r = await self._redis()
            await r.set(key, str(user_id), ex=ttl)
            logger.debug(f"Redis SET {key} (TTL={ttl}s)")
            return True
        except Exception as e:
            logger.warning(f"Redis 存储 Refresh Token 失败: {e}")
            return False

    async def validate_token(self, jti: str) -> Optional[int]:
        """验证 Token 是否在 Redis 中有效

        Returns:
            user_id 如果有效，None 如果已撤销/不存在
        """
        try:
            key = self._token_key(jti)
            r = await self._redis()
            val = await r.get(key)
            if val:
                return int(val)
            return None
        except Exception as e:
            logger.warning(f"Redis 验证 Token 失败: {e}")
            return None  # Redis 不可用时降级为仅 JWT 校验

    async def validate_refresh_token(self, jti: str) -> Optional[int]:
        """验证 Refresh Token 是否有效"""
        try:
            key = self._refresh_key(jti)
            r = await self._redis()
            val = await r.get(key)
            if val:
                return int(val)
            return None
        except Exception as e:
            logger.warning(f"Redis 验证 Refresh Token 失败: {e}")
            return None

    async def delete_token(self, jti: str) -> bool:
        """删除 Access Token（退出登录）"""
        try:
            key = self._token_key(jti)
            r = await self._redis()
            await r.delete(key)
            logger.debug(f"Redis DEL {key}")
            return True
        except Exception as e:
            logger.warning(f"Redis 删除 Token 失败: {e}")
            return False

    async def delete_refresh_token(self, jti: str) -> bool:
        """删除 Refresh Token"""
        try:
            key = self._refresh_key(jti)
            r = await self._redis()
            await r.delete(key)
            logger.debug(f"Redis DEL {key}")
            return True
        except Exception as e:
            logger.warning(f"Redis 删除 Refresh Token 失败: {e}")
            return False

    # ── 角色/权限缓存 ─────────────────────────────────────────

    async def cache_roles(self, user_id: int, roles: List[str]) -> bool:
        """缓存用户角色 → Redis"""
        try:
            key = self._roles_key(user_id)
            r = await self._redis()
            await r.set(key, json.dumps(roles), ex=self.USER_CACHE_TTL)
            logger.debug(f"Redis SET {key} -> {roles}")
            return True
        except Exception as e:
            logger.warning(f"Redis 缓存角色失败: {e}")
            return False

    async def get_roles(self, user_id: int) -> Optional[List[str]]:
        """从 Redis 读取用户角色"""
        try:
            key = self._roles_key(user_id)
            r = await self._redis()
            val = await r.get(key)
            if val:
                return json.loads(val)
            return None
        except Exception as e:
            logger.warning(f"Redis 读取角色失败: {e}")
            return None

    async def cache_permissions(self, user_id: int, perms: List[str]) -> bool:
        """缓存用户权限码 → Redis"""
        try:
            key = self._perms_key(user_id)
            r = await self._redis()
            await r.set(key, json.dumps(perms), ex=self.USER_CACHE_TTL)
            logger.debug(f"Redis SET {key} -> {len(perms)} perms")
            return True
        except Exception as e:
            logger.warning(f"Redis 缓存权限失败: {e}")
            return False

    async def get_permissions(self, user_id: int) -> Optional[List[str]]:
        """从 Redis 读取用户权限码"""
        try:
            key = self._perms_key(user_id)
            r = await self._redis()
            val = await r.get(key)
            if val:
                return json.loads(val)
            return None
        except Exception as e:
            logger.warning(f"Redis 读取权限失败: {e}")
            return None

    async def cache_user_info(self, user_id: int, info: Dict[str, Any]) -> bool:
        """缓存用户基本信息 → Redis"""
        try:
            key = self._info_key(user_id)
            r = await self._redis()
            await r.set(key, json.dumps(info, default=str), ex=self.USER_CACHE_TTL)
            return True
        except Exception as e:
            logger.warning(f"Redis 缓存用户信息失败: {e}")
            return False

    async def get_user_info(self, user_id: int) -> Optional[Dict[str, Any]]:
        """从 Redis 读取用户基本信息"""
        try:
            key = self._info_key(user_id)
            r = await self._redis()
            val = await r.get(key)
            if val:
                return json.loads(val)
            return None
        except Exception as e:
            logger.warning(f"Redis 读取用户信息失败: {e}")
            return None

    # ── 登录失败计数（防暴力破解）────────────────────────────

    async def increment_login_fail(self, username: str) -> int:
        """登录失败计数 +1，返回当前失败次数"""
        try:
            key = self._login_fail_key(username)
            r = await self._redis()
            count = await r.incr(key)
            await r.expire(key, self.LOGIN_FAIL_TTL, nx=True)
            logger.warning(f"登录失败计数 username={username} count={count}")
            return count
        except Exception as e:
            logger.warning(f"Redis 登录失败计数异常: {e}")
            return 0  # Redis 不可用时降级放行

    async def is_login_locked(self, username: str) -> bool:
        """检查登录是否被临时锁定（失败次数 >= 阈值）"""
        try:
            key = self._login_fail_key(username)
            r = await self._redis()
            count = await r.get(key)
            if count and int(count) >= self.LOGIN_FAIL_MAX:
                ttl = await r.ttl(key)
                logger.warning(f"登录已被临时锁定 username={username} 剩余={ttl}s")
                return True
            return False
        except Exception as e:
            logger.warning(f"Redis 检查登录锁定异常: {e}")
            return False  # Redis 不可用时降级放行

    async def reset_login_fail(self, username: str) -> bool:
        """登录成功后清除失败计数"""
        try:
            key = self._login_fail_key(username)
            r = await self._redis()
            await r.delete(key)
            return True
        except Exception as e:
            logger.warning(f"Redis 清除登录失败计数异常: {e}")
            return False

    # ── Token 黑名单（退出登录时拉黑 access token）───────────

    async def blacklist_access_token(self, jti: str, ttl: int) -> bool:
        """将 access token 的 jti 加入黑名单

        Args:
            jti: Token 的唯一 ID
            ttl: 黑名单有效期（秒），应设为 token 剩余有效时间
        """
        try:
            if ttl <= 0:
                return False  # token 已自然过期，无需拉黑
            key = self._blacklist_key(jti)
            r = await self._redis()
            await r.set(key, "1", ex=ttl)
            logger.debug(f"Redis 黑名单 SET {key} (TTL={ttl}s)")
            return True
        except Exception as e:
            logger.warning(f"Redis 黑名单写入失败: {e}")
            return False

    async def is_blacklisted(self, jti: str) -> bool:
        """检查 access token 是否在黑名单中"""
        try:
            key = self._blacklist_key(jti)
            r = await self._redis()
            return await r.exists(key) > 0
        except Exception as e:
            logger.warning(f"Redis 黑名单检查异常: {e}")
            return False  # Redis 不可用时降级放行

    # ── 批量清理 ──────────────────────────────────────────────

    async def clear_user_cache(self, user_id: int) -> None:
        """清除用户所有认证缓存（角色变更后调用）"""
        keys = [self._roles_key(user_id), self._perms_key(user_id), self._info_key(user_id)]
        try:
            r = await self._redis()
            await r.delete(*keys)
            logger.debug(f"Redis 清除用户缓存 user_id={user_id}")
        except Exception as e:
            logger.warning(f"Redis 清除缓存失败: {e}")


# 全局单例
auth_redis = AuthRedisService()
