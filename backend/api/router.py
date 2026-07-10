# backend/api/router.py

from fastapi import APIRouter

from backend.api.v1 import auth
from backend.api.v1 import chat

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(chat.router)
