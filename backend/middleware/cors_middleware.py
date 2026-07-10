# backend/middleware/cors_middleware.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.settings import settings


def setup_cors(app: FastAPI) -> None:
    """配置 CORS，来源白名单从 settings.allowed_origins 读取"""
    origins = settings.allowed_origins or ["http://localhost:5173"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-API-Deprecated"],
    )
