# backend/graph/checkpoint/checkpoint_config.py

from typing import Optional
from loguru import logger


def create_checkpoint_saver(ttl: int = 3600):
    """创建 Checkpoint Saver（优先 Redis，回退 Memory）

    Args:
        ttl: Checkpoint 过期时间（秒，仅 Redis 有效）

    Returns:
        RedisSaver 或 MemorySaver 实例
    """
    try:
        from langgraph.checkpoint.redis import RedisSaver
        import redis.asyncio as aioredis
        from backend.core.redis import get_redis_url

        redis_url = get_redis_url()
        logger.info(f"创建 RedisSaver: {redis_url} (TTL={ttl}s)")
        async_redis = aioredis.from_url(
            redis_url, decode_responses=False, max_connections=20
        )
        saver = RedisSaver(async_redis)
        saver.ttl = ttl
        return saver
    except (ImportError, Exception) as e:
        logger.warning(f"RedisSaver 不可用 ({e})，回退 MemorySaver")
        from langgraph.checkpoint.memory import MemorySaver
        return MemorySaver()


# 向后兼容别名
create_redis_saver = create_checkpoint_saver
