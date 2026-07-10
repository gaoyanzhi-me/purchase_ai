# backend/core/redis.py

import redis.asyncio as redis
from loguru import logger

from backend.settings import settings


def get_redis_url() -> str:
    """获取 Redis 连接 URL"""
    if settings.redis_password:
        return f"redis://:{settings.redis_password}@{settings.redis_host}:{settings.redis_port}/{settings.redis_db}"
    return f"redis://{settings.redis_host}:{settings.redis_port}/{settings.redis_db}"


async def create_redis_pool() -> redis.Redis:
    """创建 Redis 连接池"""
    try:
        pool = redis.from_url(
            get_redis_url(),
            decode_responses=True,
            max_connections=20,
        )
        await pool.ping()
        logger.info("Redis 连接成功")
        return pool
    except Exception as e:
        logger.error(f"Redis 连接失败: {e}")
        raise


redis_client: redis.Redis = None  # type: ignore


async def init_redis():
    """初始化 Redis"""
    global redis_client
    redis_client = await create_redis_pool()


async def close_redis():
    """关闭 Redis"""
    global redis_client
    if redis_client:
        await redis_client.close()
        logger.info("Redis 连接已关闭")
