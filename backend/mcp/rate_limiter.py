# backend/mcp/rate_limiter.py

import time
from typing import Dict

from loguru import logger


class TokenBucket:
    """令牌桶限流器"""

    def __init__(self, rate: float, capacity: int):
        self.rate = rate
        self.capacity = capacity
        self.tokens = float(capacity)
        self.last_refill = time.monotonic()

    def _refill(self):
        now = time.monotonic()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
        self.last_refill = now

    def consume(self, tokens: int = 1) -> bool:
        self._refill()
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False


class MCPRateLimiter:
    """MCP 限流管理器"""

    def __init__(self):
        self._buckets: Dict[str, TokenBucket] = {}

    def get_bucket(self, key: str, rate: float, capacity: int) -> TokenBucket:
        if key not in self._buckets:
            self._buckets[key] = TokenBucket(rate, capacity)
        return self._buckets[key]

    async def check(self, tool_name: str, user_id: str) -> bool:
        tool_key = f"tool:{tool_name}"
        tool_bucket = self._buckets.get(tool_key)
        if tool_bucket and not tool_bucket.consume():
            logger.warning(f"Tool 限流触发: {tool_name}")
            return False

        user_key = f"user:{user_id}"
        user_bucket = self.get_bucket(user_key, rate=100/60, capacity=100)
        if not user_bucket.consume():
            logger.warning(f"用户限流触发: user_id={user_id}")
            return False

        return True
