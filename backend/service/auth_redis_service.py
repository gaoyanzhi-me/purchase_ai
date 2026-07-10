# backend/service/auth_redis_service.py
"""认证/鉴权 Redis 缓存层

Redis 存储结构:
  auth:token:{jti}          → user_id  (TTL = access_token 过期时间)
  auth:refresh:{jti}         → user_id  (TTL = refresh_token 过期时间)
  auth:user:{user_id}:roles  → ["ROLE_ADMIN", ...]  (TTL = 3600s)
  auth:user:{user_id}:perms  → ["auth:login", ...]  (TTL = 3600s)
  auth:user:{user_id}:info   → {user_id, username, ...}  (TTL = 3600s)
"""

import json
from typing import Optional, List, Dict, Any

from loguru import logger

from backend.core.redis import redis_client
from backend.settings import settings


class AuthRedisService:
    """认证相关 Redis 操作"""

    # TTL 常量
    USER_CACHE_TTL = 3600  # 角色/权限/用户信息缓存 1 小时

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

    # ── Token 操作 ────────────────────────────────────────────

    async def store_access_token(self, jti: str, user_id: int) -> bool:
        """存储 Access Token → Redis"""
        try:
            key = self._token_key(jti)
            ttl = settings.jwt_access_token_expire_minutes * 60
            await redis_client.set(key, str(user_id), ex=ttl)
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
            await redis_client.set(key, str(user_id), ex=ttl)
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
            val = await redis_client.get(key)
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
            val = await redis_client.get(key)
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
            await redis_client.delete(key)
            logger.debug(f"Redis DEL {key}")
            return True
        except Exception as e:
            logger.warning(f"Redis 删除 Token 失败: {e}")
            return False

    async def delete_refresh_token(self, jti: str) -> bool:
        """删除 Refresh Token"""
        try:
            key = self._refresh_key(jti)
            await redis_client.delete(key)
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
            await redis_client.set(key, json.dumps(roles), ex=self.USER_CACHE_TTL)
            logger.debug(f"Redis SET {key} -> {roles}")
            return True
        except Exception as e:
            logger.warning(f"Redis 缓存角色失败: {e}")
            return False

    async def get_roles(self, user_id: int) -> Optional[List[str]]:
        """从 Redis 读取用户角色"""
        try:
            key = self._roles_key(user_id)
            val = await redis_client.get(key)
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
            await redis_client.set(key, json.dumps(perms), ex=self.USER_CACHE_TTL)
            logger.debug(f"Redis SET {key} -> {len(perms)} perms")
            return True
        except Exception as e:
            logger.warning(f"Redis 缓存权限失败: {e}")
            return False

    async def get_permissions(self, user_id: int) -> Optional[List[str]]:
        """从 Redis 读取用户权限码"""
        try:
            key = self._perms_key(user_id)
            val = await redis_client.get(key)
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
            await redis_client.set(key, json.dumps(info, default=str), ex=self.USER_CACHE_TTL)
            return True
        except Exception as e:
            logger.warning(f"Redis 缓存用户信息失败: {e}")
            return False

    async def get_user_info(self, user_id: int) -> Optional[Dict[str, Any]]:
        """从 Redis 读取用户基本信息"""
        try:
            key = self._info_key(user_id)
            val = await redis_client.get(key)
            if val:
                return json.loads(val)
            return None
        except Exception as e:
            logger.warning(f"Redis 读取用户信息失败: {e}")
            return None

    # ── 批量清理 ──────────────────────────────────────────────

    async def clear_user_cache(self, user_id: int) -> None:
        """清除用户所有认证缓存（角色变更后调用）"""
        keys = [self._roles_key(user_id), self._perms_key(user_id), self._info_key(user_id)]
        try:
            await redis_client.delete(*keys)
            logger.debug(f"Redis 清除用户缓存 user_id={user_id}")
        except Exception as e:
            logger.warning(f"Redis 清除缓存失败: {e}")


# 全局单例
auth_redis = AuthRedisService()
