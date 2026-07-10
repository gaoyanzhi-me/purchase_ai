# backend/mcp/retry.py

import asyncio
from typing import TypeVar, Callable, Awaitable

from loguru import logger

T = TypeVar("T")

RETRYABLE_EXCEPTIONS = (
    TimeoutError,
    ConnectionError,
    ConnectionRefusedError,
    OSError,
)


async def retry_with_backoff(
    fn: Callable[..., Awaitable[T]],
    *args,
    max_retries: int = 3,
    backoff_base: float = 1.0,
    backoff_multiplier: float = 2.0,
    max_backoff: float = 10.0,
    **kwargs,
) -> T:
    """指数退避重试"""
    last_exception = None

    for attempt in range(max_retries + 1):
        try:
            result = await fn(*args, **kwargs)
            if attempt > 0:
                logger.info(f"重试成功 attempt={attempt}/{max_retries}")
            return result
        except RETRYABLE_EXCEPTIONS as e:
            last_exception = e
            if attempt < max_retries:
                delay = min(
                    backoff_base * (backoff_multiplier ** attempt),
                    max_backoff,
                )
                logger.warning(
                    f"调用失败，准备重试 attempt={attempt}/{max_retries} "
                    f"delay={delay:.1f}s error={e}"
                )
                await asyncio.sleep(delay)
            else:
                logger.error(f"重试全部失败 max_retries={max_retries} error={e}")
                raise

    raise last_exception
