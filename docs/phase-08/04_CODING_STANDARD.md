# 04 编码标准

> **文档版本:** v1.0
>
> **所属阶段:** Phase 08 — Development Specification
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 04_CODING_SPECIFICATION.md（架构层编码规范）
>
> **冻结原则:** 本文档与 Phase 01 04_CODING_SPECIFICATION.md 互补，定义代码格式化、Lint、类型检查、命名等工程层面的编码标准。架构层规范（Repository / Service / Graph / API）以 Phase 01 为准。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改本文档与 Phase 01 04_CODING_SPECIFICATION.md 中任一规范。
Python 代码必须通过 ruff check + ruff format + mypy 三关检查。
TypeScript/Vue 代码必须通过 eslint + prettier + vue-tsc 三关检查。
严禁跳过任一 Lint 规则（规则冲突时修改代码而非规则）。
严禁使用 any 类型（TypeScript）和 Any 类型（Python，除非调用第三方库）。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台中代码质量的工程层面标准，包括：

- Python 代码格式化与 Lint 规范
- TypeScript / Vue 代码格式化与 Lint 规范
- 类型注解规范
- 命名规范
- 注释与文档字符串规范
- 导入规范
- 代码风格约定

本文件与 Phase 01 04_CODING_SPECIFICATION.md 互补——Phase 01 定义架构层编码规范，本文档定义工程层面编码标准。

---

## 2. Python 代码标准

### 2.1 格式化工具

| 工具 | 用途 | 配置 |
|------|------|------|
| ruff | Lint + Format | `backend/pyproject.toml` [tool.ruff] |
| mypy | 静态类型检查 | `backend/pyproject.toml` [tool.mypy] |

### 2.2 Ruff 配置

```toml
# backend/pyproject.toml

[tool.ruff]
line-length = 100
target-version = "py312"
exclude = [
    ".venv",
    "__pycache__",
    ".pytest_cache",
    "migrations",
]

[tool.ruff.lint]
select = [
    "E",     # pycodestyle errors
    "W",     # pycodestyle warnings
    "F",     # pyflakes
    "I",     # isort (import order)
    "N",     # pep8-naming
    "UP",    # pyupgrade
    "B",     # flake8-bugbear
    "C4",    # flake8-comprehensions
    "SIM",   # flake8-simplify
    "TCH",   # flake8-type-checking
    "RUF",   # ruff-specific rules
]

ignore = [
    "E501",  # line-length handled by formatter
    "B008",  # allow function call in arg defaults (needed for FastAPI Depends)
]

[tool.ruff.lint.isort]
known-first-party = ["backend"]
force-sort-within-sections = true

[tool.ruff.format]
quote-style = "double"
indent-style = "space"
skip-magic-trailing-comma = false
line-ending = "lf"
```

### 2.3 Mypy 配置

```toml
# backend/pyproject.toml

[tool.mypy]
python_version = "3.12"
strict = true
ignore_missing_imports = true

# 对特定模块放宽规则
[[tool.mypy.overrides]]
module = [
    "loguru",
    "passlib.*",
    "jose.*",
    "langchain.*",
    "langgraph.*",
]
ignore_missing_imports = true
```

### 2.4 Python 类型注解规范

```python
# ── 必须完整类型注解 ──

from typing import Optional, List, Dict, Any, Sequence, AsyncGenerator, TypeVar

# 函数签名
async def get_user_by_id(
    user_id: int,
    include_deleted: bool = False,
) -> Optional[User]:
    ...

# 异步生成器
async def stream_events(
    session_id: str,
) -> AsyncGenerator[Dict[str, Any], None]:
    ...

# 泛型 Repository
T = TypeVar("T", bound=DeclarativeBase)

class BaseRepository(Generic[T]):
    async def get_by_id(self, id: int) -> Optional[T]:
        ...

# ── 禁止事项 ──

# 禁止: 不写返回类型
def process_data(data):               # ✗ 缺少类型

# 禁止: 使用 Any 替代具体类型
def handle(event: Any) -> Any:        # ✗ 泛化了

# 正确:
def handle(event: ChatEvent) -> ProcessResult:  # ✓
    ...

# 禁止: 使用 Optional[X] = None 替代必须有值的情况
def get_user(user_id: Optional[int] = None) -> User:  # ✗ 可能为 None
    ...

# 正确:
def get_user(user_id: int) -> User:                  # ✓ 明确要求
    ...
```

### 2.5 Python 命名规范

| 元素 | 格式 | 示例 |
|------|------|------|
| 包/模块 | snake_case | `user_repository.py` |
| 类 | PascalCase | `UserRepository` |
| 函数/方法 | snake_case | `get_user_by_id` |
| 变量 | snake_case | `user_id`, `access_token` |
| 常量 | UPPER_SNAKE_CASE | `MAX_RETRY_COUNT` |
| 私有成员 | _leading_underscore | `_cache`, `_build_query` |
| 双私有成员 | __double_underscore | `__init_engine`（极少数情况） |
| 布尔变量 | is_ / has_ 前缀 | `is_active`, `has_permission` |
| DTO 类 | 名词 + 后缀 | `LoginRequest`, `TokenResponse` |
| Service 类 | 名词 + Service | `AuthService`, `ChatService` |
| Repository 类 | 名词 + Repository | `UserRepository` |
| Graph 类 | 名词 + Graph | `RequirementGraph` |

### 2.6 Python 导入顺序

```python
# 1. 标准库
import asyncio
import json
from datetime import datetime
from typing import Optional, List

# 2. 第三方库
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from loguru import logger

# 3. 项目内部（按层级）
from backend.settings import settings
from backend.model.user import User
from backend.repository.user_repository import UserRepository
from backend.service.auth_service import AuthService
```

### 2.7 Python 文档字符串规范

```python
def login(
    username: str,
    password: str,
    remember_me: bool = False,
) -> TokenResponse:
    """
    用户登录，验证凭证并返回 JWT Token。

    Args:
        username: 用户名，长度 3-50 字符。
        password: 明文密码，服务端进行 bcrypt 比对。
        remember_me: 如果为 True，Refresh Token 有效期延长至 30 天。

    Returns:
        TokenResponse 包含 access_token 和 refresh_token。

    Raises:
        AuthenticationError: 用户名或密码错误。
        AccountDisabledError: 账号已被禁用。
        ValidationError: 输入参数校验失败。

    Example:
        >>> result = await login("admin", "Admin@123")
        >>> print(result.access_token)
        "eyJhbGciOi..."
    """
    ...
```

---

## 3. TypeScript / Vue 代码标准

### 3.1 格式化与 Lint 工具

| 工具 | 用途 | 配置 |
|------|------|------|
| ESLint | Lint 检查 | `frontend/.eslintrc.cjs` |
| Prettier | 代码格式化 | `frontend/.prettierrc` |
| vue-tsc | Vue + TypeScript 类型检查 | `frontend/tsconfig.json` |

### 3.2 ESLint 配置

```javascript
// frontend/.eslintrc.cjs

module.exports = {
  root: true,
  env: {
    browser: true,
    es2024: true,
    node: true,
  },
  extends: [
    "eslint:recommended",
    "@vue/typescript/recommended",
    "plugin:vue/vue3-recommended",
    "@vue/prettier",
  ],
  parser: "vue-eslint-parser",
  parserOptions: {
    parser: "@typescript-eslint/parser",
    ecmaVersion: 2024,
    sourceType: "module",
  },
  rules: {
    // Vue 组件命名（多单词）
    "vue/multi-word-component-names": "error",

    // 禁止 console（生产构建报错）
    "no-console": process.env.NODE_ENV === "production" ? "warn" : "off",

    // 禁止 debugger（始终报错）
    "no-debugger": "error",

    // 禁止 any 类型（警告）
    "@typescript-eslint/no-explicit-any": "warn",

    // 未使用的变量（错误）
    "@typescript-eslint/no-unused-vars": [
      "error",
      { argsIgnorePattern: "^_" },
    ],

    // Props 默认值
    "vue/require-default-prop": "error",

    // 组件顺序
    "vue/order-in-components": "error",
  },
};
```

### 3.3 Prettier 配置

```json
// frontend/.prettierrc

{
  "semi": true,
  "singleQuote": false,
  "tabWidth": 2,
  "trailingComma": "all",
  "printWidth": 100,
  "bracketSpacing": true,
  "arrowParens": "always",
  "endOfLine": "lf",
  "vueIndentScriptAndStyle": false
}
```

### 3.4 TypeScript 类型注解规范

```typescript
// ── 必须完整类型注解 ──

// 接口定义
interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: number;
  metadata?: Record<string, string>;
}

// 泛型
interface ApiResponse<T> {
  code: number;
  message: string;
  data: T;
}

// 函数签名
async function login(
  username: string,
  password: string,
): Promise<ApiResponse<TokenData>> {
  // ...
}

// Vue 3 Composition API
import { ref, computed, type Ref } from "vue";

const messages: Ref<ChatMessage[]> = ref([]);
const isLoading = ref<boolean>(false);
const errorMessage = ref<string | null>(null);

// 计算属性
const hasMessages = computed<boolean>(() => messages.value.length > 0);

// Props（使用 defineProps + 泛型或类型声明）
interface Props {
  sessionId: string;
  title?: string;
}
const props = withDefaults(defineProps<Props>(), {
  title: "新对话",
});

// Emits
const emit = defineEmits<{
  (e: "send", message: string): void;
  (e: "clear"): void;
}>();

// ── 禁止事项 ──

// 禁止: any 类型
function process(data: any): any { }        // ✗

// 禁止: 省略返回类型
async function fetchData() { }               // ✗ 缺少返回类型

// 正确:
async function fetchData(): Promise<User[]> { }  // ✓

// 禁止: 使用 as 强制类型转换（除非确实无法避免）
const user = data as User;                    // ✗ 绕过了类型检查

// 正确: 使用类型守卫或先校验
if (isUser(data)) {
  const user: User = data;                    // ✓
}
```

### 3.5 TypeScript / Vue 命名规范

| 元素 | 格式 | 示例 |
|------|------|------|
| Vue 组件文件 | PascalCase | `ChatPanel.vue` |
| 视图页面 | PascalCase + View 后缀 | `LoginView.vue` |
| 组合式函数 | camelCase + use 前缀 | `useAuth`, `useSSE` |
| Pinia Store | camelCase + use 前缀 + Store 后缀 | `useAuthStore` |
| 接口/类型 | PascalCase | `ChatMessage`, `ApiResponse` |
| Props | camelCase | `sessionId`, `isLoading` |
| 事件 | kebab-case（模板中） | `@update:model-value` |
| 常量 | UPPER_SNAKE_CASE | `API_BASE_URL`, `MAX_MESSAGE_LENGTH` |
| 私有变量 | _leading_underscore | `_internalCache` |
| 枚举值 | UPPER_SNAKE_CASE | `MessageRole.USER` |

### 3.6 Vue 组件规范

```vue
<!--
  组件: ChatInput
  用途: 聊天输入框组件，支持文本输入和文件上传
  Props:
    - disabled (boolean): 是否禁用输入
    - placeholder (string): 占位文本
  Emits:
    - send: 发送消息时触发，参数为消息文本
    - upload: 上传文件时触发，参数为 File 对象
-->

<script setup lang="ts">
import { ref, computed, type Ref } from "vue";

// ── Props ──
interface Props {
  disabled?: boolean;
  placeholder?: string;
}

const props = withDefaults(defineProps<Props>(), {
  disabled: false,
  placeholder: "请输入您的采购需求...",
});

// ── Emits ──
const emit = defineEmits<{
  (e: "send", message: string): void;
  (e: "upload", file: File): void;
}>();

// ── State ──
const messageText = ref<string>("");
const isUploading = ref<boolean>(false);

// ── Computed ──
const canSend = computed<boolean>(
  () => messageText.value.trim().length > 0 && !props.disabled
);

// ── Methods ──
function handleSend(): void {
  if (!canSend.value) return;
  emit("send", messageText.value.trim());
  messageText.value = "";
}

function handleKeydown(event: KeyboardEvent): void {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    handleSend();
  }
}
</script>

<template>
  <div class="chat-input">
    <textarea
      v-model="messageText"
      :disabled="disabled"
      :placeholder="placeholder"
      class="chat-input__textarea"
      @keydown="handleKeydown"
    />
    <button
      class="chat-input__send-btn"
      :disabled="!canSend"
      @click="handleSend"
    >
      发送
    </button>
  </div>
</template>

<style scoped>
.chat-input {
  display: flex;
  gap: 12px;
  padding: 16px;
  border-top: 1px solid var(--el-border-color-light);
}

.chat-input__textarea {
  flex: 1;
  resize: none;
  min-height: 40px;
  max-height: 120px;
  padding: 8px 12px;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  font-size: 14px;
  line-height: 1.5;
}

.chat-input__send-btn {
  align-self: flex-end;
  padding: 8px 24px;
  border: none;
  border-radius: 8px;
  background: var(--el-color-primary);
  color: #ffffff;
  cursor: pointer;
}

.chat-input__send-btn:disabled {
  background: var(--el-color-info-light-5);
  cursor: not-allowed;
}
</style>
```

---

## 4. Loguru 日志规范

### 4.1 日志级别

| 级别 | 使用场景 | 示例 |
|------|----------|------|
| DEBUG | 详细的调试信息（开发环境） | 函数入参/出参、Graph 状态、Prompt 内容 |
| INFO | 一般性业务事件 | 用户登录、会话创建、Graph 调度开始/完成 |
| WARNING | 可恢复的异常情况 | 重试成功、降级处理、配置缺失但有默认值 |
| ERROR | 错误但系统可继续运行 | MCP 调用失败、LLM 返回异常、数据库查询失败 |
| CRITICAL | 严重错误，系统可能无法运行 | 数据库连接断开、Redis 不可用、启动失败 |

### 4.2 日志格式

```python
# backend/settings.py

from loguru import logger
import sys

def setup_logging(settings: Settings) -> None:
    """配置 Loguru 日志输出"""

    # 移除默认 handler
    logger.remove()

    # 控制台输出（开发环境彩色）
    logger.add(
        sys.stdout,
        level=settings.log_level,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        ),
        colorize=True,
    )

    # 文件输出（生产环境）
    logger.add(
        settings.log_file,
        level="INFO",
        format=(
            "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
            "{level: <8} | "
            "{name}:{function}:{line} | "
            "{message}"
        ),
        rotation=settings.log_rotation,
        retention=settings.log_retention,
        compression="zip",
        enqueue=True,  # 异步写入，不阻塞主线程
    )
```

### 4.3 日志使用规范

```python
# ── 正确用法 ──
from loguru import logger

# 简单日志
logger.info("用户登录成功: user_id={}", user_id)
logger.warning("MCP 调用超时，准备重试: tool={}, attempt={}", tool_name, attempt)
logger.error("数据库查询失败: query={}, error={}", query, error)

# 带异常信息
try:
    result = await risky_operation()
except Exception as e:
    logger.error("操作失败: {}", str(e), exc_info=True)

# 上下文绑定
with logger.contextualize(session_id=session_id):
    logger.info("开始处理对话")
    # 所有在此上下文的日志都会绑定 session_id

# ── 禁止用法 ──
print("debug info")         # ✗ 禁止使用 print
logging.info("message")     # ✗ 禁止使用 logging
logger.info(f"user={user}")  # ✗ 禁止使用 f-string（惰性求值失效）
```

---

## 5. 异常处理规范

### 5.1 异常体系

```python
# backend/exceptions.py

from enum import Enum


class ErrorCode(str, Enum):
    """全局错误码"""

    # 通用
    UNKNOWN_ERROR = "UNKNOWN_ERROR"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_FOUND = "NOT_FOUND"
    INTERNAL_ERROR = "INTERNAL_ERROR"

    # 认证
    AUTH_INVALID_CREDENTIALS = "AUTH_INVALID_CREDENTIALS"
    AUTH_TOKEN_EXPIRED = "AUTH_TOKEN_EXPIRED"
    AUTH_TOKEN_INVALID = "AUTH_TOKEN_INVALID"
    AUTH_ACCOUNT_DISABLED = "AUTH_ACCOUNT_DISABLED"

    # 业务
    SESSION_NOT_FOUND = "SESSION_NOT_FOUND"
    GRAPH_EXECUTION_FAILED = "GRAPH_EXECUTION_FAILED"
    MCP_CALL_FAILED = "MCP_CALL_FAILED"
    MCP_TIMEOUT = "MCP_TIMEOUT"
    FILE_PARSE_FAILED = "FILE_PARSE_FAILED"


class AppException(Exception):
    """应用基础异常"""

    def __init__(
        self,
        error_code: ErrorCode,
        message: str,
        status_code: int = 500,
        details: dict | None = None,
    ):
        self.error_code = error_code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)


class AuthenticationError(AppException):
    def __init__(self, message: str = "用户名或密码错误"):
        super().__init__(
            error_code=ErrorCode.AUTH_INVALID_CREDENTIALS,
            message=message,
            status_code=401,
        )


class TokenExpiredError(AppException):
    def __init__(self):
        super().__init__(
            error_code=ErrorCode.AUTH_TOKEN_EXPIRED,
            message="Token 已过期，请重新登录",
            status_code=401,
        )


class NotFoundError(AppException):
    def __init__(self, resource: str, identifier: str):
        super().__init__(
            error_code=ErrorCode.NOT_FOUND,
            message=f"{resource} 不存在: {identifier}",
            status_code=404,
        )


class MCPCallError(AppException):
    def __init__(self, tool_name: str, reason: str):
        super().__init__(
            error_code=ErrorCode.MCP_CALL_FAILED,
            message=f"MCP 调用失败 [{tool_name}]: {reason}",
            status_code=502,
        )
```

### 5.2 异常处理模式

```python
# ── API 层 ──
# 不要 try-except，让全局异常处理器拦截

# ── Service 层 ──
async def process_requirement(self, message: str) -> dict:
    try:
        # 调用 Graph
        result = await self.requirement_graph.ainvoke(...)
        return result
    except AppException:
        raise  # 已知异常直接传递
    except Exception as e:
        logger.error("处理需求失败: {}", str(e), exc_info=True)
        raise AppException(
            error_code=ErrorCode.INTERNAL_ERROR,
            message="处理需求时发生内部错误",
            status_code=500,
        )

# ── Repository 层 ──
async def get_by_id(self, id: int) -> ModelType:
    try:
        result = await self.db.execute(...)
        if result is None:
            raise NotFoundError("记录", str(id))
        return result
    except AppException:
        raise
    except SQLAlchemyError as e:
        logger.error("数据库查询失败: {}", str(e), exc_info=True)
        raise AppException(
            error_code=ErrorCode.INTERNAL_ERROR,
            message="数据库操作失败",
        )
```

### 5.3 全局异常处理器

```python
# backend/api/exception_handlers.py

from fastapi import Request, FastAPI
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from loguru import logger
from backend.exceptions import AppException, ErrorCode


def register_exception_handlers(app: FastAPI) -> None:
    """注册全局异常处理器"""

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        logger.warning(
            "AppException: code={}, message={}, path={}",
            exc.error_code,
            exc.message,
            request.url.path,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error_code": exc.error_code.value,
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(ValidationError)
    async def validation_exception_handler(request: Request, exc: ValidationError):
        logger.warning("ValidationError: path={}, errors={}", request.url.path, exc.errors())
        return JSONResponse(
            status_code=422,
            content={
                "error_code": ErrorCode.VALIDATION_ERROR.value,
                "message": "请求参数校验失败",
                "details": exc.errors(),
            },
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(
            "Unhandled Exception: type={}, message={}, path={}",
            type(exc).__name__,
            str(exc),
            request.url.path,
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error_code": ErrorCode.INTERNAL_ERROR.value,
                "message": "服务器内部错误",
            },
        )
```

---

## 6. SQLAlchemy 2.x 规范

### 6.1 模型定义

```python
# backend/model/user.py

from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from backend.model.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
```

### 6.2 Repository 查询

```python
# 使用 select() + async session.execute()
from sqlalchemy import select

async def get_by_username(self, username: str) -> Optional[User]:
    stmt = select(User).where(User.username == username)
    result = await self.db.execute(stmt)
    return result.scalar_one_or_none()
```

---

## 7. Pydantic v2 规范

### 7.1 DTO 定义

```python
# backend/dto/auth_dto.py

from pydantic import BaseModel, Field, field_validator


class LoginRequest(BaseModel):
    username: str = Field(
        ..., min_length=3, max_length=50,
        description="用户名",
        examples=["admin"],
    )
    password: str = Field(
        ..., min_length=6, max_length=128,
        description="密码",
    )

    @field_validator("username")
    @classmethod
    def username_must_not_contain_spaces(cls, v: str) -> str:
        if " " in v:
            raise ValueError("用户名不能包含空格")
        return v.strip()


class TokenResponse(BaseModel):
    access_token: str = Field(..., description="访问令牌")
    refresh_token: str = Field(..., description="刷新令牌")
    token_type: str = Field(default="bearer", description="令牌类型")
    username: str = Field(..., description="用户名")
```

---

## 8. 禁止事项总览

### 8.1 Python

```
严禁使用 print()，统一使用 Loguru。
严禁使用 logging 模块，统一使用 Loguru。
严禁使用 f-string 拼接日志消息。
严禁使用裸 except:（必须 except Exception as e:）。
严禁忽略异常（pass / return None）。
严禁缺失类型注解。
严禁使用 Any 替代具体类型（除非调用无类型的第三方库）。
严禁在 __init__.py 中写业务代码。
严禁使用相对导入（统一绝对导入）。
严禁在模块顶层实例化数据库连接（必须懒加载）。
```

### 8.2 TypeScript / Vue

```
严禁使用 any 类型。
严禁使用 as 强制类型转换（除非确实无法避免且有注释说明）。
严禁在 template 中写复杂逻辑（放入 computed 或 methods）。
严禁直接操作 DOM（使用 ref + Vue 响应式）。
严禁在 Pinia Store 外部直接修改 state（必须通过 action）。
严禁在组件中直接调用 axios（必须通过 Pinia action 或 service 层）。
严禁使用 ! 非空断言操作符。
严禁在 CSS 中使用 !important。
```

---

## 9. AI Coding Constraints

```
Python 代码必须通过 ruff check、ruff format --check、mypy 三关零错误才能合入。
TypeScript/Vue 代码必须通过 eslint、prettier --check、vue-tsc --noEmit 三关零错误才能合入。
命名规范必须严格遵守本文档和 Phase 01 的规定。
所有函数/方法必须包含类型注解和文档字符串。
异常必须使用全局异常体系（ErrorCodes），不得自定义新异常类。
日志必须使用 Loguru，不得使用 print 或 logging。
```
