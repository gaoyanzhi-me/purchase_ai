# backend/middleware/log_middleware.py

import time

from fastapi import Request
from loguru import logger

from backend.core.metrics import http_requests_total, http_request_duration_seconds, http_requests_in_progress


async def log_middleware(request: Request, call_next):
    """记录每个请求的耗时和状态码，并上报 Prometheus 指标"""
    method = request.method
    path = request.url.path

    # 归一化路径：去掉 /api/v1 前缀，保留路由模板
    display_path = path
    if display_path.startswith("/api/v1/"):
        display_path = display_path[7:]  # 去掉 "/api/v1"

    # 跳过 /metrics 和 /health 的指标记录（避免基数爆炸）
    skip_metrics = display_path in ("/metrics", "/health", "/api/v1/health")

    if not skip_metrics:
        http_requests_in_progress.labels(method=method, path=display_path).inc()

    start_time = time.time()
    response = await call_next(request)
    elapsed_s = time.time() - start_time
    elapsed_ms = elapsed_s * 1000

    logger.info(
        f"{method} {path} "
        f"status={response.status_code} "
        f"elapsed={elapsed_ms:.0f}ms"
    )

    if not skip_metrics:
        status = str(response.status_code)
        http_requests_total.labels(method=method, path=display_path, status=status).inc()
        http_request_duration_seconds.labels(method=method, path=display_path).observe(elapsed_s)
        http_requests_in_progress.labels(method=method, path=display_path).dec()

    return response
