# backend/graph/retry/retry_handler.py

import asyncio
from typing import Callable, Any, TypeVar, Optional

from loguru import logger

T = TypeVar("T")

MAX_RETRIES = 3
BACKOFF_BASE = 2.0
BACKOFF_MAX = 30.0


class RetryableError(Exception):
    """可重试异常标记"""
    pass


class NonRetryableError(Exception):
    """不可重试异常标记"""
    pass


async def retry_with_backoff(
    func: Callable[..., Any],
    *args: Any,
    max_retries: int = MAX_RETRIES,
    retry_count: int = 0,
    **kwargs: Any,
) -> Any:
    """指数退避重试执行"""
    current_retry = retry_count
    last_exception: Optional[Exception] = None

    for attempt in range(current_retry, max_retries + 1):
        try:
            result = await func(*args, **kwargs)
            logger.debug(f"函数执行成功: {func.__name__}, attempt={attempt}")
            return result
        except RetryableError as e:
            last_exception = e
            wait_time = min(BACKOFF_BASE ** attempt, BACKOFF_MAX)
            logger.warning(
                f"可重试异常, 第 {attempt + 1}/{max_retries} 次尝试, "
                f"等待 {wait_time:.1f}s: {e}"
            )
            await asyncio.sleep(wait_time)
        except NonRetryableError as e:
            logger.error(f"不可重试异常: {e}")
            raise
        except Exception as e:
            last_exception = e
            wait_time = min(BACKOFF_BASE ** attempt, BACKOFF_MAX)
            logger.warning(
                f"未知异常, 第 {attempt + 1}/{max_retries} 次尝试, "
                f"等待 {wait_time:.1f}s: {e}"
            )
            await asyncio.sleep(wait_time)

    logger.error(f"函数超过最大重试次数: {func.__name__}, max_retries={max_retries}")
    raise last_exception or Exception("超过最大重试次数")
