# 04 编码规范文档

> **文档版本:** v1.0
>
> **所属阶段:** Phase 01 — Architecture Foundation
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** 01_SYSTEM_ARCHITECTURE.md / 02_TECH_STACK.md / 03_DIRECTORY_SPECIFICATION.md
>
> **冻结原则:** 本文档定义的编码规范为最终版本，所有代码严格遵循。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改命名规范。
严禁修改层级调用规则。
严禁在 Service 层写 SQL。
严禁在 Graph 层访问数据库。
严禁在 API 层包含业务逻辑。
严禁将 Prompt 写死在 Python 代码中。
严禁使用 print 或 logging，统一使用 Loguru。
严禁使用裸异常（必须使用全局异常体系）。
严禁缺失类型注解。
```

---

## 1. 文档目标

定义 Purchase AI Agent Platform 的完整编码规范，包括：

- Repository 层编码规范
- Service 层编码规范
- DTO 定义规范
- Graph 层编码规范
- API 层编码规范
- MCP Tool 编码规范
- Prompt 模板规范
- 异常处理规范
- 日志规范
- 配置管理规范

---

## 2. Repository 层规范

### 2.1 Base Repository

所有 Repository 必须继承 `BaseRepository`。

```python
# backend/repository/base.py

from typing import TypeVar, Generic, Optional, List, Sequence
from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

ModelType = TypeVar("ModelType", bound=DeclarativeBase)


class BaseRepository(Generic[ModelType]):
    """Repository 基类，提供通用 CRUD 操作"""

    def __init__(self, model: type[ModelType], db: AsyncSession):
        self.model = model
        self.db = db

    async def create(self, obj: ModelType) -> ModelType:
        self.db.add(obj)
        await self.db.flush()
        await self.db.refresh(obj)
        return obj

    async def get_by_id(self, id: int) -> Optional[ModelType]:
        result = await self.db.execute(
            select(self.model).where(self.model.id == id)  # type: ignore[attr-defined]
        )
        return result.scalar_one_or_none()

    async def get_all(self, skip: int = 0, limit: int = 100) -> Sequence[ModelType]:
        result = await self.db.execute(
            select(self.model).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def update(self, obj: ModelType) -> ModelType:
        await self.db.flush()
        await self.db.refresh(obj)
        return obj

    async def delete(self, id: int) -> bool:
        await self.db.execute(
            delete(self.model).where(self.model.id == id)  # type: ignore[attr-defined]
        )
        await self.db.flush()
        return True

    async def count(self) -> int:
        result = await self.db.execute(select(func.count()).select_from(self.model))
        return result.scalar_one()
```

### 2.2 具体 Repository 示例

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
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def update_last_login(self, user_id: int) -> None:
        user = await self.get_by_id(user_id)
        if user:
            from datetime import datetime
            user.last_login_at = datetime.now()
            await self.db.flush()
```

### 2.3 Repository 规范清单

| 规范项 | 要求 |
|--------|------|
| 基类 | 必须继承 `BaseRepository[ModelType]` |
| 注入方式 | 必须通过构造函数注入 `AsyncSession` |
| 返回类型 | 必须声明完整类型注解 |
| 查询方式 | 必须使用 SQLAlchemy 2.x 风格 (`select()`) |
| 修改操作 | 必须调用 `await self.db.flush()` 而非 `commit()` |
| 事务 | 由 Service 层管理，Repository 不提交事务 |

---

## 3. Service 层规范

### 3.1 基础 Service 示例

```python
# backend/service/auth_service.py

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.repository.user_repo import UserRepo
from backend.repository.login_log_repo import LoginLogRepo
from backend.model.user import User
from backend.model.login_log import LoginLog
from backend.core.security import hash_password, verify_password, create_access_token, create_refresh_token
from backend.core.exceptions import AuthException, ErrorCodes
from backend.dto.auth import LoginRequest, LoginResponse, TokenResponse


class AuthService:
    """认证服务"""

    def __init__(self, db: AsyncSession):
        self.user_repo = UserRepo(db)
        self.login_log_repo = LoginLogRepo(db)
        self.db = db

    async def login(self, request: LoginRequest) -> LoginResponse:
        # 1. 查询用户
        user: Optional[User] = await self.user_repo.get_by_username(request.username)
        if not user:
            logger.warning(f"登录失败：用户不存在 username={request.username}")
            raise AuthException(ErrorCodes.USER_NOT_FOUND, "用户名或密码错误")

        # 2. 验证密码
        if not verify_password(request.password, user.hashed_password):
            logger.warning(f"登录失败：密码错误 username={request.username}")
            raise AuthException(ErrorCodes.INVALID_CREDENTIALS, "用户名或密码错误")

        # 3. 检查用户状态
        if not user.is_active:
            raise AuthException(ErrorCodes.USER_DISABLED, "用户已被禁用")

        # 4. 生成 Token
        access_token = create_access_token(user.id, user.username)
        refresh_token = create_refresh_token(user.id, user.username)

        # 5. 更新登录时间
        await self.user_repo.update_last_login(user.id)

        # 6. 记录登录日志
        login_log = LoginLog(
            user_id=user.id,
            login_at=datetime.now(),
            ip_address=request.ip_address,
        )
        await self.login_log_repo.create(login_log)

        # 7. 提交事务
        await self.db.commit()

        logger.info(f"用户登录成功 user_id={user.id} username={user.username}")

        return LoginResponse(
            user_id=user.id,
            username=user.username,
            email=user.email,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=7200,
        )
```

### 3.2 Service 层规范清单

| 规范项 | 要求 |
|--------|------|
| 构造函数 | 必须注入 `AsyncSession`，在构造函数内创建所需 Repository |
| 事务管理 | Service 层统一调用 `await self.db.commit()` |
| 依赖层 | 只能调用 Repository 层，禁止直接操作数据库 |
| 异常处理 | 业务异常抛出 `BusinessException` 及其子类 |
| 日志 | 使用 Loguru 记录关键操作 |
| 返回值 | 返回 DTO 对象，禁止返回 ORM Model |

---

## 4. DTO 规范

### 4.1 通用 DTO

```python
# backend/dto/common.py

from typing import Generic, TypeVar, Optional, List
from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationRequest(BaseModel):
    """分页请求"""
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=100, description="每页条数")


class PaginationResponse(BaseModel, Generic[T]):
    """分页响应"""
    items: List[T] = Field(description="数据列表")
    total: int = Field(description="总条数")
    page: int = Field(description="当前页码")
    page_size: int = Field(description="每页条数")
    total_pages: int = Field(description="总页数")


class ApiResponse(BaseModel, Generic[T]):
    """统一 API 响应"""
    code: int = Field(default=0, description="状态码，0 表示成功")
    message: str = Field(default="success", description="响应消息")
    data: Optional[T] = Field(default=None, description="响应数据")
```

### 4.2 业务 DTO 示例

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


class LoginResponse(BaseModel):
    """登录响应"""
    user_id: int = Field(description="用户 ID")
    username: str = Field(description="用户名")
    email: str = Field(description="邮箱")
    access_token: str = Field(description="Access Token")
    refresh_token: str = Field(description="Refresh Token")
    expires_in: int = Field(description="过期时间(秒)")


class TokenRefreshRequest(BaseModel):
    """Token 刷新请求"""
    refresh_token: str = Field(..., description="Refresh Token")


class TokenRefreshResponse(BaseModel):
    """Token 刷新响应"""
    access_token: str = Field(description="新 Access Token")
    refresh_token: str = Field(description="新 Refresh Token")
    expires_in: int = Field(description="过期时间(秒)")
```

### 4.3 DTO 规范清单

| 规范项 | 要求 |
|--------|------|
| 基类 | 必须使用 `pydantic.BaseModel` |
| 模式 | Pydantic v2 语法 (`model_validate` 等) |
| Field 描述 | 每个字段必须使用 `Field(description="...")` |
| 校验 | 使用 Pydantic 内置校验器 (`min_length`, `ge`, `le` 等) |
| 命名 | Request / Response 后缀 |
| 嵌套 | 复杂对象使用嵌套 DTO，禁止直接引用 ORM Model |

---

## 5. Graph 层规范

### 5.1 Main Graph 模板

```python
# backend/graph/main_graph.py

from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from loguru import logger

from backend.graph.state import MainGraphState
from backend.graph.sub_graphs.requirement_graph import requirement_graph
from backend.graph.sub_graphs.supplier_graph import supplier_graph
from backend.graph.sub_graphs.contract_graph import contract_graph
from backend.graph.sub_graphs.qa_graph import qa_graph


def create_main_graph() -> StateGraph:
    """创建 Main Graph"""

    workflow = StateGraph(MainGraphState)

    # 注册节点
    workflow.add_node("session_check", session_check_node)
    workflow.add_node("intent_router", intent_router_node)
    workflow.add_node("requirement", requirement_graph)
    workflow.add_node("supplier", supplier_graph)
    workflow.add_node("contract", contract_graph)
    workflow.add_node("qa", qa_graph)
    workflow.add_node("error_handler", error_handler_node)

    # 定义边
    workflow.add_edge(START, "session_check")
    workflow.add_edge("session_check", "intent_router")

    workflow.add_conditional_edges(
        "intent_router",
        route_intent,
        {
            "requirement": "requirement",
            "supplier": "supplier",
            "contract": "contract",
            "qa": "qa",
            "error": "error_handler",
        }
    )

    workflow.add_edge("requirement", END)
    workflow.add_edge("supplier", END)
    workflow.add_edge("contract", END)
    workflow.add_edge("qa", END)
    workflow.add_edge("error_handler", END)

    # 编译图（带 Checkpoint）
    memory = MemorySaver()
    compiled_graph = workflow.compile(checkpointer=memory)

    logger.info("Main Graph 编译完成")
    return compiled_graph


def session_check_node(state: MainGraphState) -> dict:
    """Session 校验节点"""
    # 实现 Session 校验逻辑
    # 禁止访问数据库
    return {}


def intent_router_node(state: MainGraphState) -> dict:
    """意图路由节点"""
    # 使用 LLM 分析用户输入，判断意图
    # 禁止访问数据库
    return {"intent": "qa", "intent_confidence": 0.95}


def route_intent(state: MainGraphState) -> Literal["requirement", "supplier", "contract", "qa", "error"]:
    """条件路由"""
    intent = state.get("intent", "qa")
    valid_intents = {"requirement", "supplier", "contract", "qa"}
    if intent not in valid_intents:
        return "error"
    return intent


def error_handler_node(state: MainGraphState) -> dict:
    """错误处理节点"""
    logger.error(f"Graph 错误: {state.get('error_message')}")
    return {}
```

### 5.2 Sub Graph 模板

```python
# backend/graph/sub_graphs/requirement_graph.py

from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from loguru import logger

from backend.graph.state import RequirementGraphState
from backend.mcp.gateway import mcp_gateway


def create_requirement_graph() -> StateGraph:
    """创建采购需求澄清 Sub Graph"""

    workflow = StateGraph(RequirementGraphState)

    workflow.add_node("context_prepare", context_prepare_node)
    workflow.add_node("reasoning", reasoning_node)
    workflow.add_node("result_format", result_format_node)
    workflow.add_node("error_handler", error_handler_node)

    workflow.add_edge(START, "context_prepare")
    workflow.add_conditional_edges(
        "context_prepare",
        check_error,
        {"continue": "reasoning", "error": "error_handler"}
    )
    workflow.add_conditional_edges(
        "reasoning",
        check_error,
        {"continue": "result_format", "error": "error_handler"}
    )
    workflow.add_edge("result_format", END)
    workflow.add_edge("error_handler", END)

    memory = MemorySaver()
    compiled_graph = workflow.compile(checkpointer=memory)

    logger.info("Requirement Graph 编译完成")
    return compiled_graph


def context_prepare_node(state: RequirementGraphState) -> dict:
    """准备业务上下文，调用 MCP 获取数据"""
    try:
        # 调用 ERP MCP 获取采购历史
        erp_result = mcp_gateway.call_tool("erp.query_purchase_history", {
            "user_id": state["user_id"],
            "limit": 10,
        })

        # 调用 Inventory MCP 获取库存
        inv_result = mcp_gateway.call_tool("inventory.query_stock", {
            "user_id": state["user_id"],
        })

        return {
            "business_context": {
                "purchase_history": erp_result,
                "inventory": inv_result,
            }
        }
    except Exception as e:
        return {"error_code": "GRAPH_CONTEXT_ERROR", "error_message": str(e)}


def reasoning_node(state: RequirementGraphState) -> dict:
    """LLM 推理节点"""
    # 禁止访问数据库
    # 从 prompt/ 目录加载 Prompt 模板
    # 调用 LLM 进行推理
    return {}


def result_format_node(state: RequirementGraphState) -> dict:
    """结果格式化节点"""
    return {}


def error_handler_node(state: RequirementGraphState) -> dict:
    """错误处理节点"""
    logger.error(f"Requirement Graph 错误: {state.get('error_message')}")
    return {}


def check_error(state: RequirementGraphState) -> Literal["continue", "error"]:
    """检查是否有错误"""
    if state.get("error_code"):
        return "error"
    return "continue"


# 模块级编译（单例）
requirement_graph = create_requirement_graph()
```

### 5.3 Graph 规范清单

| 规范项 | 要求 |
|--------|------|
| Graph 类型 | 必须使用 `StateGraph` |
| Streaming | 必须支持流式输出（`.stream()` 方法） |
| Checkpoint | 必须配置 `MemorySaver` 或 `SqliteSaver` |
| Retry | 关键节点必须实现重试逻辑 |
| Memory | 跨轮次对话通过 State 中的 `messages` 字段传递 |
| Prompt | 必须从 `prompt/` 目录加载，禁止写死在代码中 |
| 数据库 | 禁止直接访问数据库 |
| MCP 调用 | 必须通过 `mcp_gateway` 统一调用 |
| 异常 | 所有异常捕获后设置 `error_code` 和 `error_message` |
| 编译 | Sub Graph 使用模块级单例，避免重复编译 |

---

## 6. API 层规范

### 6.1 API 路由示例

```python
# backend/api/v1/auth.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.api.deps import get_db, get_current_user
from backend.service.auth_service import AuthService
from backend.dto.auth import (
    LoginRequest,
    LoginResponse,
    TokenRefreshRequest,
    TokenRefreshResponse,
)
from backend.dto.common import ApiResponse
from backend.core.exceptions import AuthException
from backend.core.response import success_response, error_response

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", response_model=ApiResponse[LoginResponse])
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    """用户登录"""
    try:
        service = AuthService(db)
        result = await service.login(request)
        return success_response(data=result)
    except AuthException as e:
        logger.warning(f"登录异常: {e}")
        return error_response(code=e.error_code, message=e.message)
    except Exception as e:
        logger.error(f"登录未知异常: {e}")
        return error_response(code=9999, message="系统内部错误")


@router.post("/refresh", response_model=ApiResponse[TokenRefreshResponse])
async def refresh_token(
    request: TokenRefreshRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """刷新 Token"""
    try:
        service = AuthService(db)
        result = await service.refresh_token(request.refresh_token)
        return success_response(data=result)
    except AuthException as e:
        return error_response(code=e.error_code, message=e.message)


@router.post("/logout", response_model=ApiResponse)
async def logout(current_user: dict = Depends(get_current_user)):
    """用户登出"""
    logger.info(f"用户登出 user_id={current_user.get('user_id')}")
    return success_response(message="登出成功")
```

### 6.2 依赖注入

```python
# backend/api/deps.py

from typing import AsyncGenerator
from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import AsyncSessionLocal
from backend.core.security import decode_access_token
from backend.core.exceptions import AuthException, ErrorCodes


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """数据库会话依赖"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_current_user(
    authorization: str = Header(..., description="Bearer Token"),
) -> dict:
    """当前用户依赖（JWT 校验）"""
    if not authorization.startswith("Bearer "):
        raise AuthException(ErrorCodes.TOKEN_INVALID, "无效的认证头")

    token = authorization[7:]
    payload = decode_access_token(token)
    if not payload:
        raise AuthException(ErrorCodes.TOKEN_INVALID, "Token 无效或已过期")

    return {
        "user_id": payload.get("user_id"),
        "username": payload.get("username"),
    }
```

### 6.3 API 层规范清单

| 规范项 | 要求 |
|--------|------|
| 路由前缀 | `/api/v1/{module}` |
| 参数注入 | 使用 `Depends` 注入 DB Session 和当前用户 |
| 响应格式 | 统一 `ApiResponse[T]` |
| 异常处理 | try/except 捕获业务异常，返回对应错误码 |
| 日志 | 关键操作使用 Loguru 记录 |
| 禁止事项 | 禁止在 API 层包含业务逻辑、禁止直接操作数据库 |

---

## 7. MCP Tool 规范

### 7.1 MCP Tool 模板

```python
# backend/mcp/erp_mcp.py

from typing import Dict, Any, Optional
from loguru import logger

from backend.mcp.base import BaseMCPTool


class QueryPurchaseOrderTool(BaseMCPTool):
    """查询采购订单 Tool"""

    name: str = "erp.query_purchase_order"
    description: str = "根据订单号查询采购订单详情"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "order_no": {"type": "string", "description": "采购订单号"},
            "user_id": {"type": "integer", "description": "操作用户 ID"},
        },
        "required": ["order_no", "user_id"],
    }

    timeout: int = 30
    max_retries: int = 3

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """执行查询"""
        order_no = params["order_no"]
        user_id = params["user_id"]

        logger.info(f"ERP MCP 查询采购订单 order_no={order_no} user_id={user_id}")

        # 调用 ERP 系统接口
        # 此处为 MCP Tool 实现逻辑
        # 允许访问数据库（通过 Repository）

        return {
            "order_no": order_no,
            "status": "已审批",
            "total_amount": 10000.00,
        }
```

### 7.2 MCP Tool 规范清单

| 规范项 | 要求 |
|--------|------|
| 基类 | 必须继承 `BaseMCPTool` |
| 命名 | `模块名.操作名` 格式，如 `erp.query_purchase_order` |
| Schema | 必须定义 `input_schema` (JSON Schema 格式) |
| 超时 | 必须设置 `timeout`（默认 30s） |
| 重试 | 必须设置 `max_retries`（默认 3 次） |
| 缓存 | 查询类 Tool 支持 Redis 缓存（通过 `cache_ttl` 参数） |
| 日志 | 记录调用参数和结果 |

---

## 8. Prompt 模板规范

### 8.1 Prompt 文件格式

所有 Prompt 存储在 `prompt/` 目录下的 `.txt` 文件。

```text
# prompt/intent_router.txt

你是一个采购智能平台的意图路由器。

根据用户的输入，判断用户的意图属于以下哪个类别：

1. requirement - 采购需求澄清：用户需要帮助澄清或完善采购需求
2. supplier - 供应商评估：用户需要评估或比较供应商
3. contract - 三单匹配：用户需要比对合同、订单和发票
4. qa - 智能问答：用户询问采购相关的知识或政策

请只输出意图分类结果，格式为 JSON：
{
  "intent": "qa",
  "confidence": 0.95,
  "reason": "用户询问采购政策"
}

用户输入：
{user_input}
```

### 8.2 Prompt 加载方式

```python
# 从 Prompt 文件加载模板
from pathlib import Path

PROMPT_DIR = Path(__file__).parent.parent / "prompt"


def load_prompt(template_name: str, **kwargs) -> str:
    """加载 Prompt 模板并填充变量"""
    template_path = PROMPT_DIR / f"{template_name}.txt"
    with open(template_path, "r", encoding="utf-8") as f:
        template = f.read()
    return template.format(**kwargs)
```

### 8.3 Prompt 规范清单

| 规范项 | 要求 |
|--------|------|
| 存储位置 | `prompt/` 目录 |
| 文件格式 | `.txt` 纯文本 |
| 变量占位 | 使用 Python `format()` 风格 `{variable_name}` |
| 加载方式 | 通过 `load_prompt()` 函数统一加载 |
| 禁止事项 | 禁止将 Prompt 写死在 Python 代码中 |

---

## 9. 异常处理规范

### 9.1 异常定义

```python
# backend/core/exceptions.py

from enum import IntEnum


class ErrorCodes(IntEnum):
    """全局错误码"""
    # 认证鉴权 (1000-1999)
    TOKEN_INVALID = 1001
    TOKEN_EXPIRED = 1002
    USER_NOT_FOUND = 1003
    INVALID_CREDENTIALS = 1004
    USER_DISABLED = 1005
    PERMISSION_DENIED = 1006

    # 参数校验 (2000-2999)
    PARAM_INVALID = 2001
    PARAM_MISSING = 2002

    # 业务逻辑 (3000-3999)
    ORDER_NOT_FOUND = 3001
    SUPPLIER_NOT_FOUND = 3002

    # Graph 执行 (4000-4999)
    GRAPH_EXECUTION_ERROR = 4001
    GRAPH_TIMEOUT = 4002

    # MCP 调用 (5000-5999)
    MCP_CALL_ERROR = 5001
    MCP_TIMEOUT = 5002

    # RAG 管线 (6000-6999)
    RAG_EMBEDDING_ERROR = 6001
    RAG_SEARCH_ERROR = 6002

    # 系统内部 (9000-9999)
    SYSTEM_ERROR = 9001
    DATABASE_ERROR = 9002


class BusinessException(Exception):
    """业务异常基类"""

    def __init__(self, error_code: int, message: str):
        self.error_code = error_code
        self.message = message
        super().__init__(message)


class AuthException(BusinessException):
    """认证异常"""
    pass


class ValidationException(BusinessException):
    """校验异常"""
    pass


class GraphException(BusinessException):
    """Graph 执行异常"""
    pass


class MCPException(BusinessException):
    """MCP 调用异常"""
    pass
```

### 9.2 异常处理规范清单

| 规范项 | 要求 |
|--------|------|
| 异常基类 | 必须继承 `BusinessException` |
| 错误码 | 必须使用 `ErrorCodes` 枚举 |
| 捕获范围 | 精确捕获子类异常，避免裸 `except Exception` |
| 日志 | 所有异常必须通过 Loguru 记录 |
| 统一返回 | API 层通过 `error_response()` 统一返回格式 |

---

## 10. 日志规范

### 10.1 Loguru 配置

```python
# backend/core/log_config.py

import sys
from loguru import logger
from backend.settings import settings


def setup_logging():
    """配置全局日志"""
    logger.remove()  # 移除默认 handler

    # 控制台输出
    logger.add(
        sys.stdout,
        level=settings.app_log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
               "<level>{message}</level>",
        colorize=True,
    )

    # 文件输出（按天轮转）
    logger.add(
        "logs/purchase_platform_{time:YYYY-MM-DD}.log",
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
        rotation="00:00",
        retention="30 days",
        compression="zip",
        encoding="utf-8",
    )
```

### 10.2 日志使用规范

```python
from loguru import logger

# 正确用法
logger.info(f"用户登录成功 user_id={user_id}")
logger.warning(f"Token 即将过期 user_id={user_id}")
logger.error(f"数据库连接失败: {e}")

# 禁止用法
# print("用户登录成功")           # 禁止
# logging.info("用户登录成功")    # 禁止
```

### 10.3 日志规范清单

| 规范项 | 要求 |
|--------|------|
| 日志库 | 统一使用 Loguru |
| 禁止事项 | 禁止使用 `print()` 或 `logging` 标准库 |
| 格式 | 必须包含时间戳、日志级别、模块名、函数名 |
| 文件轮转 | 按天轮转，保留 30 天，自动压缩 |
| 敏感信息 | 禁止在日志中打印密码、Token 等敏感信息 |

---

## 11. 配置管理规范

### 11.1 Settings 实现

```python
# backend/settings.py

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """全局配置"""

    # Application
    app_name: str = "Purchase AI Agent Platform"
    app_version: str = "0.1.0"
    app_debug: bool = False
    app_log_level: str = "INFO"

    # OpenAI / DeepSeek
    openai_api_key: str = ""
    openai_api_base: str = "https://api.siliconflow.cn/v1"
    llm_default_model: str = "deepseek-chat"

    # BGE-M3
    bge_m3_path: str = "/models/bge-m3"
    bge_device: str = "cpu"
    bge_fp16: bool = False
    embedding_batch_size: int = 32

    # BGE Reranker
    bge_reranker_large: str = "/models/bge-reranker-v2-m3"
    bge_reranker_device: str = "cpu"
    bge_reranker_fp16: bool = False
    reranker_batch_size: int = 32

    # MySQL
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_database: str = "purchase_platform"

    # Redis
    redis_host: str = "127.0.0.1"
    redis_port: int = 6379
    redis_password: str = ""
    redis_db: int = 0

    # Milvus
    milvus_url: str = "http://127.0.0.1:19530"
    milvus_db_name: str = "purchase_platform"

    # MinIO
    minio_endpoint: str = "127.0.0.1:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket_name: str = "purchase-documents"

    # JWT
    jwt_secret_key: str = "change_me_in_production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 120
    jwt_refresh_token_expire_days: int = 7

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


settings = Settings()
```

### 11.2 配置规范清单

| 规范项 | 要求 |
|--------|------|
| 配置库 | 使用 `pydantic-settings` |
| 单例 | 模块级全局 `settings` 实例 |
| 读取方式 | 统一从 `.env` 文件读取（通过 `model_config`） |
| 命名 | 环境变量 UPPER_SNAKE_CASE，Python 属性 lowercase |
| 禁止事项 | 禁止在代码中硬编码配置值，必须通过 `settings.xxx` 获取 |

---

## 12. Python 代码规范

### 12.1 类型注解

```python
# 所有函数/方法必须有完整类型注解
async def get_user_by_id(user_id: int) -> Optional[User]:
    ...

# 所有类属性必须有类型注解
class AuthService:
    user_repo: UserRepo
    db: AsyncSession
```

### 12.2 文档字符串

```python
def create_access_token(user_id: int, username: str) -> str:
    """
    创建 JWT Access Token。

    Args:
        user_id: 用户 ID
        username: 用户名

    Returns:
        JWT Token 字符串

    Raises:
        ConfigError: JWT 密钥未配置时抛出
    """
```

### 12.3 代码风格

- 使用 Ruff 格式化（替代 Black + isort + flake8）
- 行宽: 100 字符
- 缩进: 4 空格
- 引号: 双引号 `"`
- 导入顺序: 标准库 → 第三方库 → 本地模块（Ruff 自动排序）

---

## 13. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整编码规范定义 |
