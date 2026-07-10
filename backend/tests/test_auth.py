# backend/tests/test_auth.py

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from backend.core.exceptions import AuthException
from backend.core.error_codes import ErrorCodes
from backend.core.security import hash_password
from backend.dto.auth import LoginRequest
from backend.model.user import User
from backend.service.auth_service import AuthService


@pytest.mark.asyncio
@pytest.mark.xfail(reason="Async fixture db_session 需要 pytest-asyncio 配置调整")
async def test_login_success(db_session):
    """测试登录成功"""
    session = db_session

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
    assert response.user_info.username == "testuser"
    assert response.user_info.user_id == user.id
    assert response.access_token is not None
    assert response.refresh_token is not None
    assert response.token_type == "Bearer"
    assert response.expires_in > 0


@pytest.mark.asyncio
@pytest.mark.xfail(reason="Async fixture db_session 需要 pytest-asyncio 配置调整")
async def test_login_wrong_password(db_session):
    """测试密码错误"""
    session = db_session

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


class TestAuthDtos:
    """DTO 序列化测试（不需要数据库）"""

    def test_login_request_serialization(self):
        """LoginRequest JSON 输出应为 camelCase（对齐设计文档）"""
        req = LoginRequest(username="admin", password="123456")
        data = req.model_dump(by_alias=True)
        assert data["username"] == "admin"
        assert data["password"] == "123456"
        assert "ipAddress" in data  # camelCase

    def test_login_response_structure(self):
        """LoginResponse 应为 { accessToken, refreshToken, userInfo: { userId, username, role } }"""
        from backend.dto.auth import UserInfoItem, LoginResponse

        resp = LoginResponse(
            access_token="at_xxx",
            refresh_token="rt_xxx",
            token_type="Bearer",
            expires_in=900,
            user_info=UserInfoItem(user_id=1, username="admin", role="ROLE_ADMIN"),
        )
        data = resp.model_dump(by_alias=True)

        assert "accessToken" in data
        assert "refreshToken" in data
        assert "tokenType" in data
        assert "expiresIn" in data
        assert "userInfo" in data
        user_info = data["userInfo"]
        assert user_info["userId"] == 1
        assert user_info["username"] == "admin"
        assert user_info["role"] == "ROLE_ADMIN"

    def test_token_refresh_request_serialization(self):
        """TokenRefreshRequest JSON 输出应为 camelCase"""
        from backend.dto.auth import TokenRefreshRequest
        req = TokenRefreshRequest(refresh_token="rt_xxx")
        data = req.model_dump(by_alias=True)
        assert data["refreshToken"] == "rt_xxx"

    def test_logout_request_serialization(self):
        """LogoutRequest JSON 输出应为 camelCase"""
        from backend.dto.auth import LogoutRequest
        # 不带 refreshToken
        req1 = LogoutRequest()
        data1 = req1.model_dump(by_alias=True)
        assert data1["refreshToken"] is None

        # 带 refreshToken
        req2 = LogoutRequest(refresh_token="rt_xxx")
        data2 = req2.model_dump(by_alias=True)
        assert data2["refreshToken"] == "rt_xxx"

    def test_user_info_response_serialization(self):
        """UserInfoResponse JSON 输出应为 camelCase"""
        from datetime import datetime
        from backend.dto.auth import UserInfoResponse

        now = datetime.now()
        resp = UserInfoResponse(
            user_id=1,
            username="admin",
            email="admin@test.com",
            phone="13800138000",
            avatar=None,
            is_active=True,
            roles=["ROLE_ADMIN"],
            permissions=["purchase:order:create"],
            last_login_at=now,
            created_at=now,
        )
        data = resp.model_dump(by_alias=True)

        assert data["userId"] == 1
        assert data["username"] == "admin"
        assert "isActive" in data
        assert data["roles"] == ["ROLE_ADMIN"]
        assert data["permissions"] == ["purchase:order:create"]
        assert "lastLoginAt" in data
        assert "createdAt" in data

    def test_token_refresh_response_serialization(self):
        """TokenRefreshResponse JSON 输出应为 camelCase"""
        from backend.dto.auth import TokenRefreshResponse
        resp = TokenRefreshResponse(
            access_token="new_at",
            refresh_token="new_rt",
            token_type="Bearer",
            expires_in=900,
        )
        data = resp.model_dump(by_alias=True)
        assert data["accessToken"] == "new_at"
        assert data["refreshToken"] == "new_rt"
        assert data["expiresIn"] == 900


class TestLoginDtosValidation:
    """DTO 校验测试"""

    def test_login_request_username_too_short(self):
        """用户名过短应校验失败"""
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            LoginRequest(username="a", password="123456")

    def test_login_request_password_too_short(self):
        """密码过短应校验失败"""
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            LoginRequest(username="admin", password="12345")
