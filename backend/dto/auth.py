# backend/dto/auth.py

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(..., min_length=2, max_length=50, description="用户名")
    password: str = Field(..., min_length=6, max_length=128, description="密码")
    ip_address: str = Field(default="127.0.0.1", description="客户端 IP")


class LoginResponse(BaseModel):
    """登录响应"""
    user_id: int = Field(description="用户 ID")
    username: str = Field(description="用户名")
    email: str = Field(description="邮箱")
    avatar: Optional[str] = Field(default=None, description="头像 URL")
    access_token: str = Field(description="Access Token")
    refresh_token: str = Field(description="Refresh Token")
    token_type: str = Field(default="Bearer", description="Token 类型")
    expires_in: int = Field(description="Access Token 过期时间（秒）")


class TokenRefreshRequest(BaseModel):
    """Token 刷新请求"""
    refresh_token: str = Field(..., description="Refresh Token")


class TokenRefreshResponse(BaseModel):
    """Token 刷新响应"""
    access_token: str = Field(description="新 Access Token")
    refresh_token: str = Field(description="新 Refresh Token")
    token_type: str = Field(default="Bearer", description="Token 类型")
    expires_in: int = Field(description="过期时间（秒）")


class UserInfoResponse(BaseModel):
    """当前用户信息"""
    user_id: int = Field(description="用户 ID")
    username: str = Field(description="用户名")
    email: str = Field(description="邮箱")
    phone: Optional[str] = Field(default=None, description="手机号")
    avatar: Optional[str] = Field(default=None, description="头像 URL")
    is_active: bool = Field(description="是否启用")
    roles: List[str] = Field(default_factory=list, description="角色编码列表")
    permissions: List[str] = Field(default_factory=list, description="权限编码列表")
    last_login_at: Optional[datetime] = Field(default=None, description="最后登录时间")
    created_at: datetime = Field(description="注册时间")
