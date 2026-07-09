# 01 认证模块

> **文档版本:** v1.0
>
> **所属阶段:** Phase 02 — Platform Foundation
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档
>
> **冻结原则:** 本文档定义的认证模块设计为最终版本。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改 Token 签发逻辑。
严禁修改密码哈希算法（bcrypt）。
严禁修改 JWT Payload 结构。
严禁修改 Token 有效期配置。
严禁在 API 层编写认证逻辑（必须走 Service → Repository）。
```

---

## 1. 文档目标

定义 Purchase AI Agent Platform 的认证模块完整设计，包括：

- 用户登录/注册/登出
- JWT Access Token + Refresh Token 双 Token 机制
- bcrypt 密码哈希
- 登录日志记录
- Token 刷新与撤销策略
- 完整的 API / DTO / Service / Repository 定义
- 前端登录页面设计

---

## 2. 业务流程

### 2.1 登录流程

```mermaid
sequenceDiagram
    participant U as 用户
    participant FE as Vue3 前端
    participant API as FastAPI
    participant SVC as AuthService
    participant REPO as UserRepo
    participant DB as MySQL
    participant LOG as LoginLogRepo

    U->>FE: 输入用户名 + 密码
    FE->>FE: 前端表单校验
    FE->>API: POST /api/v1/auth/login
    API->>SVC: login(request)
    SVC->>REPO: get_by_username(username)
    REPO->>DB: SELECT * FROM sys_user WHERE username=?
    DB-->>REPO: User 记录
    REPO-->>SVC: User / None

    alt 用户不存在
        SVC-->>API: AuthException(USER_NOT_FOUND)
        API-->>FE: {code:1003, message:"用户名或密码错误"}
    end

    SVC->>SVC: bcrypt.verify(password, hashed)
    alt 密码错误
        SVC-->>API: AuthException(INVALID_CREDENTIALS)
        API-->>FE: {code:1004, message:"用户名或密码错误"}
    end

    SVC->>SVC: 生成 Access Token (2h) + Refresh Token (7d)
    SVC->>REPO: update_last_login(user_id)
    SVC->>LOG: create(login_log)
    SVC->>DB: commit()
    SVC-->>API: LoginResponse
    API-->>FE: {code:0, data:{access_token, refresh_token, user}}

    FE->>FE: localStorage.setItem('access_token')
    FE->>FE: localStorage.setItem('refresh_token')
    FE->>FE: Pinia auth store 更新状态
    FE->>FE: 路由跳转到 Dashboard
```

### 2.2 Token 刷新流程

```mermaid
sequenceDiagram
    participant FE as Vue3
    participant API as FastAPI
    participant SVC as AuthService

    Note over FE: Access Token 即将过期 / 已过期
    FE->>API: POST /api/v1/auth/refresh
    Note over FE,API: Body: {refresh_token}
    API->>SVC: refresh_token(refresh_token)
    SVC->>SVC: 解析 Refresh Token
    SVC->>SVC: 验证签名 + 有效期 + type=refresh
    alt Refresh Token 无效
        SVC-->>API: AuthException(TOKEN_INVALID)
        API-->>FE: {code:1001}
        FE->>FE: 清空 Token，跳转登录页
    end
    SVC->>SVC: 生成新 Access Token + Refresh Token
    SVC-->>API: TokenRefreshResponse
    API-->>FE: {code:0, data:{access_token, refresh_token}}

    FE->>FE: 更新 localStorage
    FE->>FE: 重试之前的请求
```

### 2.3 Axios 拦截器自动刷新

```mermaid
flowchart TD
    A[发起 API 请求] --> B{响应 code=1002?}
    B -->|否| C[正常返回]
    B -->|是| D{正在刷新中?}
    D -->|是| E[等待刷新完成]
    D -->|否| F[POST /auth/refresh]
    F --> G{刷新成功?}
    G -->|是| H[更新 Token, 重试请求]
    G -->|否| I[清空 Token, 跳转登录页]
    E --> H
    H --> A
```

---

## 3. 数据库表

使用 Phase 01 中已定义的表，无需新增表：

- `sys_user` — 用户表（已有 username / hashed_password / is_active / last_login_at）
- `login_log` — 登录日志表（已有 user_id / login_at / ip_address / user_agent / status / fail_reason）

---

## 4. DTO 定义

### 4.1 认证 DTO

```python
# backend/dto/auth.py

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(..., min_length=2, max_length=50, description="用户名")
    password: str = Field(..., min_length=6, max_length=128, description="密码")
    ip_address: str = Field(default="127.0.0.1", description="客户端 IP")


class RegisterRequest(BaseModel):
    """注册请求"""
    username: str = Field(..., min_length=2, max_length=50, description="用户名")
    email: str = Field(..., max_length=100, description="邮箱")
    password: str = Field(..., min_length=6, max_length=128, description="密码")
    confirm_password: str = Field(..., min_length=6, max_length=128, description="确认密码")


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
    last_login_at: Optional[datetime] = Field(default=None, description="最后登录时间")
    created_at: datetime = Field(description="注册时间")
```

---

## 5. Repository 层

### 5.1 UserRepo（扩展）

```python
# backend/repository/user_repo.py

from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.model.user import User
from backend.repository.base import BaseRepository


class UserRepo(BaseRepository[User]):
    """用户 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(User, db)

    async def get_by_username(self, username: str) -> Optional[User]:
        result = await self.db.execute(
            select(User).where(
                User.username == username,
                User.is_deleted == False,
            )
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(
            select(User).where(
                User.email == email,
                User.is_deleted == False,
            )
        )
        return result.scalar_one_or_none()

    async def exists_by_username(self, username: str) -> bool:
        result = await self.db.execute(
            select(User.id).where(User.username == username, User.is_deleted == False)
        )
        return result.scalar_one_or_none() is not None

    async def exists_by_email(self, email: str) -> bool:
        result = await self.db.execute(
            select(User.id).where(User.email == email, User.is_deleted == False)
        )
        return result.scalar_one_or_none() is not None

    async def update_last_login(self, user_id: int) -> None:
        from datetime import datetime
        user = await self.get_by_id(user_id)
        if user:
            user.last_login_at = datetime.now()
            await self.db.flush()
```

### 5.2 LoginLogRepo

```python
# backend/repository/login_log_repo.py

from typing import List
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.model.login_log import LoginLog
from backend.repository.base import BaseRepository


class LoginLogRepo(BaseRepository[LoginLog]):
    """登录日志 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(LoginLog, db)

    async def get_by_user_id(
        self, user_id: int, skip: int = 0, limit: int = 20
    ) -> List[LoginLog]:
        result = await self.db.execute(
            select(LoginLog)
            .where(LoginLog.user_id == user_id)
            .order_by(desc(LoginLog.login_at))
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_by_user_id(self, user_id: int) -> int:
        from sqlalchemy import func
        result = await self.db.execute(
            select(func.count()).select_from(LoginLog).where(LoginLog.user_id == user_id)
        )
        return result.scalar_one()
```

---

## 6. Service 层

### 6.1 AuthService

```python
# backend/service/auth_service.py

from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.repository.user_repo import UserRepo
from backend.repository.login_log_repo import LoginLogRepo
from backend.model.user import User
from backend.model.login_log import LoginLog
from backend.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
)
from backend.core.exceptions import AuthException, ErrorCodes
from backend.dto.auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    TokenRefreshRequest,
    TokenRefreshResponse,
    UserInfoResponse,
)


class AuthService:
    """认证服务"""

    def __init__(self, db: AsyncSession):
        self.user_repo = UserRepo(db)
        self.login_log_repo = LoginLogRepo(db)
        self.db = db

    async def login(self, request: LoginRequest) -> LoginResponse:
        """用户登录"""

        # 1. 查询用户（不在错误信息中区分"用户不存在"和"密码错误"，防止用户名枚举）
        user: Optional[User] = await self.user_repo.get_by_username(request.username)
        if not user:
            logger.warning(f"登录失败：用户不存在 username={request.username}")
            raise AuthException(
                ErrorCodes.INVALID_CREDENTIALS,
                "用户名或密码错误",
            )

        # 2. 验证密码
        if not verify_password(request.password, user.hashed_password):
            logger.warning(f"登录失败：密码错误 user_id={user.id}")
            # 记录失败日志
            await self._log_login(user.id, request.ip_address, status=0, fail_reason="密码错误")
            raise AuthException(
                ErrorCodes.INVALID_CREDENTIALS,
                "用户名或密码错误",
            )

        # 3. 检查状态
        if not user.is_active:
            raise AuthException(ErrorCodes.USER_DISABLED, "用户已被禁用，请联系管理员")

        # 4. 生成 Token
        access_token = create_access_token(user.id, user.username)
        refresh_token = create_refresh_token(user.id, user.username)

        # 5. 更新最后登录时间
        await self.user_repo.update_last_login(user.id)

        # 6. 记录成功日志
        await self._log_login(user.id, request.ip_address, status=1)

        # 7. 提交事务
        await self.db.commit()

        logger.info(f"用户登录成功 user_id={user.id} username={user.username}")

        return LoginResponse(
            user_id=user.id,
            username=user.username,
            email=user.email,
            avatar=user.avatar,
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="Bearer",
            expires_in=7200,
        )

    async def register(self, request: RegisterRequest) -> LoginResponse:
        """用户注册"""

        # 1. 密码一致性校验
        if request.password != request.confirm_password:
            raise AuthException(ErrorCodes.PARAM_INVALID, "两次输入的密码不一致")

        # 2. 用户名唯一性校验
        if await self.user_repo.exists_by_username(request.username):
            raise AuthException(ErrorCodes.DATA_DUPLICATE, "用户名已存在")

        # 3. 邮箱唯一性校验
        if await self.user_repo.exists_by_email(request.email):
            raise AuthException(ErrorCodes.DATA_DUPLICATE, "邮箱已存在")

        # 4. 创建用户
        user = User(
            username=request.username,
            email=request.email,
            hashed_password=hash_password(request.password),
            is_active=True,
        )
        await self.user_repo.create(user)
        await self.db.commit()

        logger.info(f"用户注册成功 user_id={user.id} username={user.username}")

        # 5. 自动登录（生成 Token）
        access_token = create_access_token(user.id, user.username)
        refresh_token = create_refresh_token(user.id, user.username)

        return LoginResponse(
            user_id=user.id,
            username=user.username,
            email=user.email,
            avatar=None,
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="Bearer",
            expires_in=7200,
        )

    async def refresh_token(self, request: TokenRefreshRequest) -> TokenRefreshResponse:
        """刷新 Token"""

        # 1. 解析 Refresh Token
        payload = decode_refresh_token(request.refresh_token)
        if not payload:
            raise AuthException(ErrorCodes.TOKEN_INVALID, "Refresh Token 无效或已过期")

        user_id = payload.get("user_id")
        username = payload.get("username")

        # 2. 校验用户是否存在且启用
        user = await self.user_repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise AuthException(ErrorCodes.USER_DISABLED, "用户不存在或已被禁用")

        # 3. 签发新 Token
        new_access_token = create_access_token(user_id, username)
        new_refresh_token = create_refresh_token(user_id, username)

        logger.info(f"Token 刷新成功 user_id={user_id}")

        return TokenRefreshResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="Bearer",
            expires_in=7200,
        )

    async def get_current_user_info(self, user_id: int) -> UserInfoResponse:
        """获取当前用户信息"""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise AuthException(ErrorCodes.USER_NOT_FOUND, "用户不存在")

        return UserInfoResponse(
            user_id=user.id,
            username=user.username,
            email=user.email,
            phone=user.phone,
            avatar=user.avatar,
            is_active=user.is_active,
            last_login_at=user.last_login_at,
            created_at=user.created_at,
        )

    async def _log_login(
        self,
        user_id: int,
        ip_address: str,
        status: int,
        fail_reason: Optional[str] = None,
    ) -> None:
        """记录登录日志（内部方法）"""
        login_log = LoginLog(
            user_id=user_id,
            login_at=datetime.now(),
            ip_address=ip_address,
            status=status,
            fail_reason=fail_reason,
        )
        await self.login_log_repo.create(login_log)
```

---

## 7. 安全工具实现

```python
# backend/core/security.py

from datetime import datetime, timedelta
from typing import Optional
import bcrypt
import jwt

from backend.settings import settings


def hash_password(password: str) -> str:
    """密码哈希"""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """密码验证"""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def create_access_token(user_id: int, username: str) -> str:
    """创建 Access Token（有效期 2 小时）"""
    now = datetime.now()
    payload = {
        "user_id": user_id,
        "username": username,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_access_token_expire_minutes),
        "type": "access",
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: int, username: str) -> str:
    """创建 Refresh Token（有效期 7 天）"""
    now = datetime.now()
    payload = {
        "user_id": user_id,
        "username": username,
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
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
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
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
```

---

## 8. API 层

```python
# backend/api/v1/auth.py

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.api.deps import get_db, get_current_user
from backend.service.auth_service import AuthService
from backend.dto.auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    TokenRefreshRequest,
    TokenRefreshResponse,
    UserInfoResponse,
)
from backend.dto.common import ApiResponse
from backend.core.exceptions import AuthException, BusinessException
from backend.core.response import success_response, error_response

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", response_model=ApiResponse[LoginResponse])
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    """用户登录"""
    try:
        service = AuthService(db)
        result = await service.login(request)
        return success_response(data=result, message="登录成功")
    except AuthException as e:
        logger.warning(f"登录业务异常: [{e.error_code}] {e.message}")
        return error_response(code=e.error_code, message=e.message)
    except Exception as e:
        logger.error(f"登录未知异常: {e}")
        return error_response(code=9001, message="系统内部错误")


@router.post("/register", response_model=ApiResponse[LoginResponse])
async def register(request: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """用户注册"""
    try:
        service = AuthService(db)
        result = await service.register(request)
        return success_response(data=result, message="注册成功")
    except AuthException as e:
        return error_response(code=e.error_code, message=e.message)
    except Exception as e:
        logger.error(f"注册未知异常: {e}")
        return error_response(code=9001, message="系统内部错误")


@router.post("/refresh", response_model=ApiResponse[TokenRefreshResponse])
async def refresh_token(request: TokenRefreshRequest, db: AsyncSession = Depends(get_db)):
    """刷新 Token"""
    try:
        service = AuthService(db)
        result = await service.refresh_token(request)
        return success_response(data=result, message="Token 刷新成功")
    except AuthException as e:
        return error_response(code=e.error_code, message=e.message)
    except Exception as e:
        logger.error(f"刷新 Token 异常: {e}")
        return error_response(code=9001, message="系统内部错误")


@router.post("/logout", response_model=ApiResponse)
async def logout(current_user: dict = Depends(get_current_user)):
    """用户登出"""
    logger.info(f"用户登出 user_id={current_user.get('user_id')}")
    return success_response(message="登出成功")


@router.get("/me", response_model=ApiResponse[UserInfoResponse])
async def get_me(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """获取当前用户信息"""
    try:
        service = AuthService(db)
        result = await service.get_current_user_info(current_user["user_id"])
        return success_response(data=result)
    except AuthException as e:
        return error_response(code=e.error_code, message=e.message)
```

---

## 9. API 接口清单

| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| POST | `/api/v1/auth/login` | 否 | 用户登录 |
| POST | `/api/v1/auth/register` | 否 | 用户注册 |
| POST | `/api/v1/auth/refresh` | 否 | 刷新 Token |
| POST | `/api/v1/auth/logout` | 是 | 用户登出 |
| GET | `/api/v1/auth/me` | 是 | 获取当前用户信息 |

---

## 10. 前端设计

### 10.1 登录页面组件树

```mermaid
graph TD
    LoginView["LoginView.vue<br/>登录页面"] --> LoginForm["el-form<br/>登录表单"]
    LoginView --> RegisterLink["注册链接"]

    LoginForm --> UsernameInput["el-input<br/>用户名"]
    LoginForm --> PasswordInput["el-input type=password<br/>密码"]
    LoginForm --> RememberCheck["el-checkbox<br/>记住密码"]
    LoginForm --> LoginButton["el-button<br/>登录按钮"]
    LoginForm --> ErrorMessage["el-alert<br/>错误提示"]
```

### 10.2 页面状态

| 状态 | 表现 |
|------|------|
| 默认 | 空白表单，焦点在用户名输入框 |
| 校验错误 | 输入框下方显示红色提示文字 |
| 加载中 | 登录按钮显示 loading 动画，禁止点击 |
| 登录失败 | 表单上方显示错误 Alert（用户名或密码错误） |
| 登录成功 | 跳转至 Dashboard 页面 |
| Token 过期 | 自动刷新 Token，失败则跳转登录页并提示"登录已过期，请重新登录" |

### 10.3 登录页面 Vue 组件

```vue
<!-- frontend/src/views/login/LoginView.vue -->

<template>
  <div class="login-container">
    <div class="login-card">
      <h1 class="login-title">采购智能 AI Agent 平台</h1>
      <el-form
        ref="formRef"
        :model="loginForm"
        :rules="rules"
        @keyup.enter="handleLogin"
      >
        <el-form-item prop="username">
          <el-input
            v-model="loginForm.username"
            placeholder="用户名"
            :prefix-icon="User"
            size="large"
          />
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            v-model="loginForm.password"
            type="password"
            placeholder="密码"
            :prefix-icon="Lock"
            size="large"
            show-password
          />
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            @click="handleLogin"
            class="login-button"
          >
            {{ loading ? '登录中...' : '登 录' }}
          </el-button>
        </el-form-item>
      </el-form>
      <div v-if="errorMessage" class="login-error">
        <el-alert :title="errorMessage" type="error" show-icon :closable="false" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock } from '@element-plus/icons-vue'
import type { FormInstance, FormRules } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { loginApi } from '@/api/auth'

const router = useRouter()
const authStore = useAuthStore()

const formRef = ref<FormInstance>()
const loading = ref(false)
const errorMessage = ref('')

const loginForm = reactive({
  username: '',
  password: '',
})

const rules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 2, max: 50, message: '用户名长度 2-50 字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 128, message: '密码长度 6-128 字符', trigger: 'blur' },
  ],
}

async function handleLogin() {
  errorMessage.value = ''

  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    const response = await loginApi(loginForm)
    authStore.setToken(response.access_token, response.refresh_token)
    authStore.setUser({
      userId: response.user_id,
      username: response.username,
      email: response.email,
      avatar: response.avatar,
    })
    router.push('/dashboard')
  } catch (error: any) {
    errorMessage.value = error.message || '登录失败，请重试'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped lang="scss">
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.login-card {
  width: 420px;
  padding: 40px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
}

.login-title {
  text-align: center;
  font-size: 24px;
  color: #303133;
  margin-bottom: 32px;
}

.login-button {
  width: 100%;
}

.login-error {
  margin-top: 16px;
}
</style>
```

### 10.4 Pinia Auth Store

```typescript
// frontend/src/stores/auth.ts

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { refreshTokenApi } from '@/api/auth'

interface UserInfo {
  userId: number
  username: string
  email: string
  avatar: string | null
}

export const useAuthStore = defineStore('auth', () => {
  const accessToken = ref<string>(localStorage.getItem('access_token') || '')
  const refreshToken = ref<string>(localStorage.getItem('refresh_token') || '')
  const user = ref<UserInfo | null>(null)

  function setToken(access: string, refresh: string) {
    accessToken.value = access
    refreshToken.value = refresh
    localStorage.setItem('access_token', access)
    localStorage.setItem('refresh_token', refresh)
  }

  function setUser(userInfo: UserInfo) {
    user.value = userInfo
  }

  function clearAuth() {
    accessToken.value = ''
    refreshToken.value = ''
    user.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  }

  async function tryRefresh(): Promise<boolean> {
    if (!refreshToken.value) return false
    try {
      const response = await refreshTokenApi(refreshToken.value)
      setToken(response.access_token, response.refresh_token)
      return true
    } catch {
      clearAuth()
      return false
    }
  }

  return {
    accessToken,
    refreshToken,
    user,
    setToken,
    setUser,
    clearAuth,
    tryRefresh,
  }
})
```

### 10.5 Axios 实例

```typescript
// frontend/src/api/index.ts

import axios from 'axios'
import { useAuthStore } from '@/stores/auth'
import router from '@/router'

let isRefreshing = false
let refreshSubscribers: Array<(token: string) => void> = []

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
})

// 请求拦截器 — 注入 Token
api.interceptors.request.use((config) => {
  const authStore = useAuthStore()
  if (authStore.accessToken) {
    config.headers.Authorization = `Bearer ${authStore.accessToken}`
  }
  return config
})

// 响应拦截器 — 自动刷新 Token
api.interceptors.response.use(
  (response) => {
    const { code, message, data } = response.data
    if (code !== 0) {
      return Promise.reject(new Error(message))
    }
    // 解包：直接返回 data，使用者无需每次 .data.data
    return data
  },
  async (error) => {
    const originalRequest = error.config
    const authStore = useAuthStore()

    // Token 过期，尝试刷新
    if (error.response?.status === 401 && !originalRequest._retry) {
      if (isRefreshing) {
        // 等待刷新完成
        return new Promise((resolve) => {
          refreshSubscribers.push((token: string) => {
            originalRequest.headers.Authorization = `Bearer ${token}`
            resolve(api(originalRequest))
          })
        })
      }

      originalRequest._retry = true
      isRefreshing = true

      const success = await authStore.tryRefresh()
      if (success) {
        refreshSubscribers.forEach((cb) => cb(authStore.accessToken))
        refreshSubscribers = []
        originalRequest.headers.Authorization = `Bearer ${authStore.accessToken}`
        isRefreshing = false
        return api(originalRequest)
      }

      isRefreshing = false
      authStore.clearAuth()
      router.push('/login')
    }

    return Promise.reject(error)
  },
)

export default api
```

---

## 11. 异常处理

| 场景 | 错误码 | 处理方式 |
|------|--------|----------|
| 用户名不存在 | 1004 | 返回"用户名或密码错误"（不区分） |
| 密码错误 | 1004 | 返回"用户名或密码错误"，记录登录失败日志 |
| 用户被禁用 | 1005 | 返回"用户已被禁用，请联系管理员" |
| Access Token 过期 | 1002 | 前端自动用 Refresh Token 刷新 |
| Refresh Token 过期 | 1001 | 前端清空 Token，跳转登录页 |
| 用户名重复 | 3003 | 注册时校验，返回"用户名已存在" |
| 邮箱重复 | 3003 | 注册时校验，返回"邮箱已存在" |
| 两次密码不一致 | 2001 | 注册时前端校验 + 后端校验 |

---

## 12. 安全要求

| 安全措施 | 实现方式 |
|----------|----------|
| 密码存储 | bcrypt 哈希（12 轮 salt） |
| 密码传输 | HTTPS + POST Body（非 URL 参数） |
| Token 传输 | HTTP Header `Authorization: Bearer <token>` |
| Token 存储 | localStorage（仅 SPA 场景） |
| 防暴力破解 | Redis 限流：同一 IP 5 分钟内最多 10 次登录尝试 |
| 防用户名枚举 | 登录失败统一返回"用户名或密码错误" |
| CORS | 仅允许前端域名 |

---

## 13. 边界条件

| 边界 | 处理 |
|------|------|
| 首次注册后 | 自动生成 Token 并跳转 Dashboard |
| Token 在请求中过期 | 拦截器自动静默刷新 |
| 多 Tab 同时刷新 Token | 通过 `isRefreshing` 锁防止并发刷新 |
| 用户在被删除后 Token 仍有效 | 每次校验 `get_current_user` 依赖查数据库 |
| 超长用户名/密码 | DTO 层 `max_length` 限制 |

---

## 14. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整认证模块设计 |
