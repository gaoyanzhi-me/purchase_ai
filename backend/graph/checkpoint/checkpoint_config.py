# backend/graph/checkpoint/checkpoint_config.py

import redis.asyncio as aioredis
from langgraph.checkpoint.redis import RedisSaver
from loguru import logger
from backend.core.redis import get_redis_url


def create_redis_saver(ttl: int = 3600) -> RedisSaver:
    """创建 Redis Checkpoint Saver"""
    redis_url = get_redis_url()
    logger.info(f"创建 RedisSaver: {redis_url} (TTL={ttl}s)")
    async_redis = aioredis.from_url(redis_url, decode_responses=False, max_connections=20)
    saver = RedisSaver(async_redis)
    saver.ttl = ttl
    return saver
