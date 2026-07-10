# backend/api/router.py

from fastapi import APIRouter

from backend.api.v1 import auth
from backend.api.v1 import chat

api_router = APIRouter()


@api_router.get("/health", tags=["System"])
async def health_check():
    """健康检查端点"""
    return {"status": "ok", "version": "0.1.0"}


api_router.include_router(auth.router)
api_router.include_router(chat.router)
