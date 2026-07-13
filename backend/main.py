# backend/main.py

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from loguru import logger

# 导入所有 MCP Tool 确保注册到 Gateway
import backend.mcp  # noqa: F401
import backend.model.budget  # noqa: F401
import backend.model.contract  # noqa: F401
import backend.model.conversation_memory  # noqa: F401
import backend.model.inventory  # noqa: F401
import backend.model.invoice  # noqa: F401
import backend.model.login_log  # noqa: F401
import backend.model.match_batch  # noqa: F401
import backend.model.permission  # noqa: F401
import backend.model.purchase_order  # noqa: F401
import backend.model.role  # noqa: F401
import backend.model.session  # noqa: F401
import backend.model.supplier  # noqa: F401
import backend.model.system_config  # noqa: F401
# 导入所有模型确保注册（Phase 01 验收标准：启动时自动建表）
import backend.model.user  # noqa: F401
from backend.api.router import api_router
from backend.core.database import engine
from backend.core.error_codes import ErrorCodes, HTTP_STATUS_MAP
from backend.core.exceptions import BusinessException
from backend.core.log_config import setup_logging
from backend.core.metrics import get_metrics_response
from backend.middleware.cors_middleware import setup_cors
from backend.middleware.log_middleware import log_middleware
from backend.middleware.request_id_middleware import RequestIDMiddleware
from backend.model.base import Base
from backend.settings import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    setup_logging()
    logger.info(f"{settings.app_name} v{settings.app_version} 启动中...")

    # 启动时：初始化 Redis
    try:
        from backend.core.redis import init_redis
        await init_redis()
    except Exception as e:
        logger.warning(f"Redis 初始化失败（降级运行）: {e}")

    # 启动时：创建数据库表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("数据库表初始化完成")

    # 启动时：初始化 GraphManager（必须在事件循环启动后）
    try:
        from backend.graph.manager.graph_manager import graph_manager
        await graph_manager.initialize()
    except Exception as e:
        logger.error(f"GraphManager 初始化失败: {e}")

    yield

    # 关闭时：释放资源
    from backend.core.redis import close_redis
    await close_redis()
    await engine.dispose()
    logger.info("数据库连接已释放")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

# 注册中间件（顺序: 由外到内 = CORS → RequestID → Log）
setup_cors(app)
app.add_middleware(RequestIDMiddleware)
app.middleware("http")(log_middleware)

# ── 全局异常处理器 ──
@app.exception_handler(BusinessException)
async def business_exception_handler(request: Request, exc: BusinessException):
    """拦截所有业务异常，返回标准 JSON 错误响应"""
    request_id = getattr(request.state, "request_id", "unknown")
    http_status = HTTP_STATUS_MAP.get(exc.error_code, 500)
    logger.warning(
        f"[{request_id}] 业务异常: [{exc.error_code}] {exc.message} "
        f"{request.method} {request.url.path}"
    )
    return JSONResponse(
        status_code=http_status,
        content={
            "code": exc.error_code,
            "message": exc.message,
            "data": None,
            "request_id": request_id,
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """兜底异常处理"""
    request_id = getattr(request.state, "request_id", "unknown")
    logger.error(
        f"[{request_id}] 未捕获异常: {type(exc).__name__}: {str(exc).replace('{', '{{').replace('}', '}}')} "
        f"{request.method} {request.url.path}",
        exc_info=True,
    )
    return JSONResponse(
        status_code=500,
        content={
            "code": ErrorCodes.SYSTEM_ERROR,
            "message": "系统内部错误",
            "data": None,
            "request_id": request_id,
        },
    )

# 注册路由
app.include_router(api_router, prefix="/api/v1")


@app.get("/api/v1/health")
async def health_check():
    """健康检查"""
    return {"code": 0, "message": "ok", "data": {"status": "healthy"}}


@app.get("/metrics")
async def metrics():
    """Prometheus 指标端点"""
    from fastapi.responses import Response
    content, media_type = get_metrics_response()
    return Response(content=content, media_type=media_type)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_debug,
    )
