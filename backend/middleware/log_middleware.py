# backend/middleware/log_middleware.py

import time

from fastapi import Request
from loguru import logger


async def log_middleware(request: Request, call_next):
    """记录每个请求的耗时和状态码"""
    start_time = time.time()
    response = await call_next(request)
    elapsed_ms = (time.time() - start_time) * 1000

    logger.info(
        f"{request.method} {request.url.path} "
        f"status={response.status_code} "
        f"elapsed={elapsed_ms:.0f}ms"
    )

    return response
