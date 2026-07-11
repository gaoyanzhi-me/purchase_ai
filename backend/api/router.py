# backend/api/router.py

from fastapi import APIRouter

from backend.api.v1 import auth
from backend.api.v1 import chat
from backend.api.v1 import chat_message
from backend.api.v1 import match
from backend.api.v1 import requirement
from backend.api.v1 import session
from backend.api.v1 import upload

api_router = APIRouter()


@api_router.get("/health", tags=["System"])
async def health_check():
    """健康检查端点"""
    return {"status": "ok", "version": "0.1.0"}


api_router.include_router(auth.router)
api_router.include_router(chat.router)
api_router.include_router(chat_message.router)
api_router.include_router(upload.router)
api_router.include_router(match.router)
api_router.include_router(requirement.router)
api_router.include_router(session.router)
