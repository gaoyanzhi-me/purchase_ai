# backend/graph/checkpoint/checkpoint_config.py

from loguru import logger


def create_checkpoint_saver(ttl: int = 3600):
    """创建 Checkpoint Saver（优先 Redis，回退 Memory）

    langgraph-checkpoint-redis v0.5+ 依赖 RediSearch 模块（FT.* 命令），
    需要 Redis Stack 或手动加载 RediSearch 模块。若 Redis 未安装该模块
    或 RedisSaver 未实现异步方法（aget_tuple），自动回退到 MemorySaver。

    Args:
        ttl: Checkpoint 过期时间（秒，仅 Redis 有效，内部转为分钟）

    Returns:
        RedisSaver 或 MemorySaver 实例
    """
    try:
        from langgraph.checkpoint.redis import AsyncRedisSaver
        from backend.core.redis import get_redis_url

        redis_url = get_redis_url()
        logger.info(f"创建 AsyncRedisSaver: {redis_url} (TTL={ttl}s)")
        saver = AsyncRedisSaver(
            redis_url=redis_url,
            ttl={"default_ttl": max(1, ttl // 60), "refresh_on_read": True},
        )
        saver.setup()
        logger.info("AsyncRedisSaver 初始化完成（索引已创建）")
        return saver
    except ImportError as e:
        logger.warning(f"langgraph-checkpoint-redis 未安装 ({e})，回退 MemorySaver")
        from langgraph.checkpoint.memory import MemorySaver
        return MemorySaver()
    except Exception as e:
        err_msg = str(e)
        if "FT." in err_msg or "unknown command" in err_msg:
            logger.warning(
                f"RedisSaver 不可用：Redis 未安装 RediSearch 模块（FT.* 命令），"
                f"回退 MemorySaver。如需持久化 Checkpoint，请安装 Redis Stack。"
            )
        else:
            logger.warning(f"RedisSaver 不可用 ({e})，回退 MemorySaver")
        from langgraph.checkpoint.memory import MemorySaver
        return MemorySaver()


# 向后兼容别名
create_redis_saver = create_checkpoint_saver
