# backend/main.py

from contextlib import asynccontextmanager
from fastapi import FastAPI
from loguru import logger

from backend.api.router import api_router
from backend.middleware.cors_middleware import setup_cors
from backend.middleware.log_middleware import log_middleware
from backend.core.database import engine
from backend.core.log_config import setup_logging
from backend.model.base import Base
from backend.settings import settings

# 导入所有模型确保注册
import backend.model.user  # noqa: F401
import backend.model.login_log  # noqa: F401
import backend.model.conversation_memory  # noqa: F401
import backend.model.match_batch  # noqa: F401

# 导入所有 MCP Tool 确保注册到 Gateway
import backend.mcp  # noqa: F401


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    setup_logging()
    logger.info(f"{settings.app_name} v{settings.app_version} 启动中...")

    # 启动时：创建数据库表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("数据库表初始化完成")

    yield

    # 关闭时：释放资源
    await engine.dispose()
    logger.info("数据库连接已释放")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

# 注册中间件
setup_cors(app)
app.middleware("http")(log_middleware)

# 注册路由
app.include_router(api_router, prefix="/api/v1")


@app.get("/api/v1/health")
async def health_check():
    """健康检查"""
    return {"code": 0, "message": "ok", "data": {"status": "healthy"}}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_debug,
    )
