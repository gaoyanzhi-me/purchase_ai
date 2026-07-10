# backend/mcp/cache.py

import json
import hashlib
from typing import Dict, Any, Optional
from loguru import logger


class MCPCacheManager:
    """MCP 缓存管理器"""

    CACHE_PREFIX = "mcp_cache"

    def __init__(self, redis_client=None):
        self.redis = redis_client

    def _build_cache_key(
        self, server_name: str, tool_name: str, params: Dict[str, Any]
    ) -> str:
        params_json = json.dumps(params, sort_keys=True, ensure_ascii=False)
        params_hash = hashlib.md5(params_json.encode()).hexdigest()[:16]
        return f"{self.CACHE_PREFIX}:{server_name}:{tool_name}:{params_hash}"

    async def get(
        self, server_name: str, tool_name: str, params: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        if not self.redis:
            return None
        key = self._build_cache_key(server_name, tool_name, params)
        cached = await self.redis.get(key)
        if cached:
            logger.debug(f"缓存命中: {key}")
            return json.loads(cached)
        return None

    async def set(
        self,
        server_name: str,
        tool_name: str,
        params: Dict[str, Any],
        data: Dict[str, Any],
        ttl: int,
    ) -> None:
        if not self.redis or ttl <= 0:
            return
        key = self._build_cache_key(server_name, tool_name, params)
        import random
        jitter = int(ttl * 0.1 * (random.random() * 2 - 1))
        effective_ttl = max(1, ttl + jitter)
        await self.redis.setex(key, effective_ttl, json.dumps(data, ensure_ascii=False))
        logger.debug(f"缓存写入: {key} ttl={effective_ttl}s")
