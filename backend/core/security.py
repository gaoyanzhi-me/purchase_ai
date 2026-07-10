# backend/core/security.py

from datetime import datetime, timedelta
from typing import Optional

from jose import jwt, JWTError, ExpiredSignatureError
from passlib.context import CryptContext

from backend.settings import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """密码哈希"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """密码验证"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: int, username: str, tenant_id: str = "default") -> str:
    """创建 Access Token（有效期 2 小时）"""
    now = datetime.now()
    payload = {
        "user_id": user_id,
        "username": username,
        "tenant_id": tenant_id,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_access_token_expire_minutes),
        "type": "access",
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: int, username: str, tenant_id: str = "default") -> str:
    """创建 Refresh Token（有效期 7 天）"""
    now = datetime.now()
    payload = {
        "user_id": user_id,
        "username": username,
        "tenant_id": tenant_id,
        "iat": now,
        "exp": now + timedelta(days=settings.jwt_refresh_token_expire_days),
        "type": "refresh",
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> Optional[dict]:
    """解析 Access Token"""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        if payload.get("type") != "access":
            return None
        return payload
    except ExpiredSignatureError:
        return None
    except JWTError:
        return None


def decode_refresh_token(token: str) -> Optional[dict]:
    """解析 Refresh Token"""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        if payload.get("type") != "refresh":
            return None
        return payload
    except ExpiredSignatureError:
        return None
    except JWTError:
        return None
