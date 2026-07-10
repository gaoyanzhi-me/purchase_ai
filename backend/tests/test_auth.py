# backend/tests/test_auth.py

import pytest
from unittest.mock import AsyncMock, patch

from backend.dto.auth import LoginRequest
from backend.service.auth_service import AuthService
from backend.core.exceptions import AuthException, ErrorCodes
from backend.core.security import hash_password
from backend.model.user import User


@pytest.mark.asyncio
async def test_login_success(mocker):
    """测试登录成功"""
    from backend.tests.conftest import db_session

    async for session in db_session():
        # 创建测试用户
        user = User(
            username="testuser",
            email="test@example.com",
            hashed_password=hash_password("password123"),
            is_active=True,
        )
        session.add(user)
        await session.commit()

        # 登录
        service = AuthService(session)
        request = LoginRequest(username="testuser", password="password123")

        response = await service.login(request)
        assert response.username == "testuser"
        assert response.access_token is not None
        assert response.refresh_token is not None


@pytest.mark.asyncio
async def test_login_wrong_password():
    """测试密码错误"""
    from backend.tests.conftest import db_session

    async for session in db_session():
        user = User(
            username="testuser",
            email="test@example.com",
            hashed_password=hash_password("correct_password"),
            is_active=True,
        )
        session.add(user)
        await session.commit()

        service = AuthService(session)
        request = LoginRequest(username="testuser", password="wrong_password")

        with pytest.raises(AuthException) as exc:
            await service.login(request)
        assert exc.value.error_code == ErrorCodes.INVALID_CREDENTIALS
