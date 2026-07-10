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
    pool = redis.from_url(
        get_redis_url(),
        decode_responses=True,
        max_connections=20,
    )
    await pool.ping()
    logger.info("Redis 连接成功")
    return pool


# 懒加载连接（代替原来的全局变量）
_redis_client: redis.Redis | None = None
_redis_lock: bool = False


async def get_redis() -> redis.Redis:
    """获取 Redis 客户端（懒加载 + 自动重连）

    使用方式: await get_redis().set(key, value)
    """
    global _redis_client, _redis_lock

    if _redis_client is not None:
        # 检查连接是否存活
        try:
            await _redis_client.ping()
            return _redis_client
        except Exception:
            logger.warning("Redis 连接断开，尝试重新连接...")
            _redis_client = None

    if _redis_lock:
        # 其它协程正在连接，等待
        import asyncio
        for _ in range(50):  # 最多等 5 秒
            if _redis_client is not None:
                return _redis_client
            await asyncio.sleep(0.1)

    _redis_lock = True
    try:
        _redis_client = await create_redis_pool()
        return _redis_client
    except Exception as e:
        logger.error(f"Redis 连接失败: {e}")
        raise
    finally:
        _redis_lock = False


async def init_redis():
    """初始化 Redis（兼容旧代码，现在由 get_redis() 懒加载）"""
    global _redis_client
    try:
        _redis_client = await create_redis_pool()
    except Exception as e:
        logger.error(f"Redis 初始化失败: {e}")
        raise


async def close_redis():
    """关闭 Redis"""
    global _redis_client
    if _redis_client:
        await _redis_client.aclose()
        logger.info("Redis 连接已关闭")
        _redis_client = None
