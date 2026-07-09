# 06 API 架构文档

> **文档版本:** v1.0
>
> **所属阶段:** Phase 01 — Architecture Foundation
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** 01_SYSTEM_ARCHITECTURE.md / 04_CODING_SPECIFICATION.md / 05_DATABASE_ARCHITECTURE.md
>
> **冻结原则:** 本文档定义的 API 规范为最终版本，所有接口严格遵循。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改 API 路径前缀。
严禁修改请求/响应格式。
严禁修改错误码定义。
严禁修改认证方式。
严禁修改接口方法（GET/POST/PUT/DELETE）。
所有 API 必须遵循本文档规范。
```

---

## 1. 文档目标

定义 Purchase AI Agent Platform 的完整 API 架构，包括：

- RESTful API 设计规范
- 统一请求/响应格式
- 全局错误码体系
- 认证鉴权策略
- 分页规范
- SSE 流式协议
- 版本管理策略

---

## 2. API 设计规范

### 2.1 URL 设计

```text
基础路径: /api/v1/{module}/{resource}

示例:
  GET    /api/v1/auth/login
  POST   /api/v1/auth/login
  POST   /api/v1/auth/refresh
  POST   /api/v1/auth/logout

  GET    /api/v1/users              # 用户列表
  GET    /api/v1/users/{id}         # 用户详情
  POST   /api/v1/users              # 创建用户
  PUT    /api/v1/users/{id}         # 更新用户
  DELETE /api/v1/users/{id}         # 删除用户

  GET    /api/v1/roles              # 角色列表
  GET    /api/v1/roles/{id}         # 角色详情
  POST   /api/v1/roles              # 创建角色
  PUT    /api/v1/roles/{id}         # 更新角色
  DELETE /api/v1/roles/{id}         # 删除角色

  GET    /api/v1/permissions        # 权限列表（树形）
  GET    /api/v1/permissions/{id}   # 权限详情

  GET    /api/v1/dashboard/overview # 仪表盘概览
  GET    /api/v1/dashboard/stats    # 统计数据

  GET    /api/v1/system/configs     # 系统配置列表
  PUT    /api/v1/system/configs/{id} # 更新系统配置

  POST   /api/v1/chat/stream        # 对话流式（SSE）
  GET    /api/v1/chat/history       # 对话历史

  POST   /api/v1/documents/upload   # 文档上传
  GET    /api/v1/documents          # 文档列表

  GET    /api/v1/suppliers            # 供应商列表
  POST   /api/v1/suppliers/evaluate   # 供应商评估
```

### 2.2 HTTP 方法规范

| 方法 | 用途 | 示例 |
|------|------|------|
| GET | 查询资源 | `GET /api/v1/users` |
| POST | 创建资源 / 执行操作 | `POST /api/v1/users` |
| PUT | 全量更新资源 | `PUT /api/v1/users/{id}` |
| PATCH | 部分更新资源（暂不使用） | - |
| DELETE | 删除资源 | `DELETE /api/v1/users/{id}` |

### 2.3 URL 命名规范

| 规范 | 说明 | 示例 |
|------|------|------|
| 小写 | 所有路径使用小写字母 | `/users` ✓, `/Users` ✗ |
| 复数 | 资源名称使用复数 | `/users` ✓, `/user` ✗ |
| 连字符 | 多单词使用连字符 `-` | `/login-logs` ✓, `/loginLogs` ✗ |
| 层级 | 不超过 3 层 | `/api/v1/users/{id}/roles` ✓ |
| 动作 | 非 CRUD 操作使用动词 | `/chat/stream`, `/suppliers/evaluate` |

---

## 3. 统一请求/响应格式

### 3.1 统一响应结构

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| code | int | 状态码，0 表示成功，非 0 表示错误 |
| message | string | 响应消息，成功为 "success"，失败为错误描述 |
| data | object / null | 响应数据，成功时返回业务数据，失败时为 null |

### 3.2 成功响应示例

```json
// 查询列表
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [...],
    "total": 100,
    "page": 1,
    "page_size": 20,
    "total_pages": 5
  }
}

// 查询单条
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 1,
    "username": "admin",
    "email": "admin@example.com"
  }
}

// 操作成功（无返回数据）
{
  "code": 0,
  "message": "创建成功",
  "data": null
}
```

### 3.3 错误响应示例

```json
{
  "code": 1001,
  "message": "Token 无效或已过期",
  "data": null
}
```

### 3.4 统一响应工具函数

```python
# backend/core/response.py

from typing import Any, Optional
from backend.dto.common import ApiResponse


def success_response(
    data: Any = None,
    message: str = "success",
) -> ApiResponse:
    """成功响应"""
    return ApiResponse(code=0, message=message, data=data)


def error_response(
    code: int,
    message: str,
    data: Any = None,
) -> ApiResponse:
    """错误响应"""
    return ApiResponse(code=code, message=message, data=data)
```

---

## 4. 全局错误码体系

### 4.1 错误码定义

| 错误码 | 说明 | 所属分类 | HTTP 状态码 |
|--------|------|----------|------------|
| 0 | 成功 | - | 200 |
| 1001 | Token 无效 | 认证鉴权 | 401 |
| 1002 | Token 已过期 | 认证鉴权 | 401 |
| 1003 | 用户不存在 | 认证鉴权 | 401 |
| 1004 | 用户名或密码错误 | 认证鉴权 | 401 |
| 1005 | 用户已被禁用 | 认证鉴权 | 403 |
| 1006 | 权限不足 | 认证鉴权 | 403 |
| 2001 | 参数校验失败 | 参数校验 | 400 |
| 2002 | 缺少必填参数 | 参数校验 | 400 |
| 2003 | 参数格式错误 | 参数校验 | 400 |
| 3001 | 订单不存在 | 业务逻辑 | 404 |
| 3002 | 供应商不存在 | 业务逻辑 | 404 |
| 3003 | 数据重复 | 业务逻辑 | 409 |
| 4001 | Graph 执行异常 | Graph | 500 |
| 4002 | Graph 执行超时 | Graph | 504 |
| 5001 | MCP 调用失败 | MCP | 502 |
| 5002 | MCP 调用超时 | MCP | 504 |
| 6001 | Embedding 生成失败 | RAG | 500 |
| 6002 | 向量检索失败 | RAG | 500 |
| 9001 | 系统内部错误 | 系统 | 500 |
| 9002 | 数据库错误 | 系统 | 500 |
| 9003 | 文件上传失败 | 系统 | 500 |

### 4.2 错误码映射

```python
# backend/core/error_codes.py

from enum import IntEnum
from typing import Dict


class ErrorCodes(IntEnum):
    """全局错误码"""
    SUCCESS = 0

    # 认证鉴权 1000-1999
    TOKEN_INVALID = 1001
    TOKEN_EXPIRED = 1002
    USER_NOT_FOUND = 1003
    INVALID_CREDENTIALS = 1004
    USER_DISABLED = 1005
    PERMISSION_DENIED = 1006

    # 参数校验 2000-2999
    PARAM_INVALID = 2001
    PARAM_MISSING = 2002
    PARAM_FORMAT_ERROR = 2003

    # 业务逻辑 3000-3999
    ORDER_NOT_FOUND = 3001
    SUPPLIER_NOT_FOUND = 3002
    DATA_DUPLICATE = 3003

    # Graph 4000-4999
    GRAPH_EXECUTION_ERROR = 4001
    GRAPH_TIMEOUT = 4002

    # MCP 5000-5999
    MCP_CALL_ERROR = 5001
    MCP_TIMEOUT = 5002

    # RAG 6000-6999
    RAG_EMBEDDING_ERROR = 6001
    RAG_SEARCH_ERROR = 6002

    # 系统 9000-9999
    SYSTEM_ERROR = 9001
    DATABASE_ERROR = 9002
    FILE_UPLOAD_ERROR = 9003


HTTP_STATUS_MAP: Dict[int, int] = {
    0: 200,
    1001: 401, 1002: 401, 1003: 401, 1004: 401,
    1005: 403, 1006: 403,
    2001: 400, 2002: 400, 2003: 400,
    3001: 404, 3002: 404,
    3003: 409,
    4001: 500, 4002: 504,
    5001: 502, 5002: 504,
    6001: 500, 6002: 500,
    9001: 500, 9002: 500, 9003: 500,
}
```

---

## 5. 认证鉴权

### 5.1 JWT Token 设计

| 配置项 | 值 |
|--------|-----|
| 签名算法 | HS256 |
| Access Token 有效期 | 2 小时（120 分钟） |
| Refresh Token 有效期 | 7 天 |
| Token 类型 | Bearer |
| 传输方式 | HTTP Header: `Authorization: Bearer <token>` |

### 5.2 JWT Payload 结构

```json
{
  "user_id": 1,
  "username": "admin",
  "exp": 1752115200,
  "iat": 1752108000,
  "type": "access"
}
```

| 字段 | 说明 |
|------|------|
| user_id | 用户 ID |
| username | 用户名 |
| exp | 过期时间戳 |
| iat | 签发时间戳 |
| type | Token 类型（access / refresh） |

### 5.3 认证流程

```mermaid
sequenceDiagram
    participant Client as 前端
    participant API as FastAPI
    participant Auth as AuthMiddleware
    participant DB as MySQL

    Client->>API: POST /api/v1/auth/login
    API->>DB: 查询用户
    DB-->>API: 用户信息
    API->>API: 验证密码 (bcrypt)
    API-->>Client: { access_token, refresh_token }

    Client->>API: GET /api/v1/users
    API->>Auth: 校验 Authorization Header
    Auth->>Auth: 解析 JWT
    Auth->>Auth: 验证签名 + 过期时间
    Auth-->>API: user_id=1, username=admin
    API->>DB: 查询数据
    DB-->>API: 数据
    API-->>Client: { code: 0, data: [...] }

    Note over Client,API: Token 过期
    Client->>API: POST /api/v1/auth/refresh
    API-->>Client: { new_access_token, new_refresh_token }
```

### 5.4 公开接口（无需认证）

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/v1/auth/login` | POST | 用户登录 |
| `/api/v1/auth/refresh` | POST | 刷新 Token |
| `/api/v1/health` | GET | 健康检查 |
| `/docs` | GET | OpenAPI 文档 |

---

## 6. 分页规范

### 6.1 分页请求参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码（从 1 开始） |
| page_size | int | 否 | 20 | 每页条数（最大 100） |

### 6.2 分页响应格式

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      { "id": 1, "username": "admin" },
      { "id": 2, "username": "user1" }
    ],
    "total": 100,
    "page": 1,
    "page_size": 20,
    "total_pages": 5
  }
}
```

---

## 7. SSE 流式协议

### 7.1 SSE 接口

| 属性 | 值 |
|------|-----|
| 接口路径 | `/api/v1/chat/stream` |
| 请求方法 | POST |
| Content-Type | `text/event-stream` |
| 认证 | 需要 JWT Bearer Token |

### 7.2 SSE 事件类型

```text
event: token
data: {"content": "您", "index": 0}

event: token
data: {"content": "好", "index": 1}

event: tool_call
data: {"tool": "erp.query_purchase_order", "params": {"order_no": "PO-001"}}

event: tool_result
data: {"tool": "erp.query_purchase_order", "result": {"status": "已审批"}}

event: graph_node
data: {"node": "reasoning", "status": "completed"}

event: error
data: {"code": 4001, "message": "Graph 执行异常"}

event: done
data: {"total_tokens": 128, "elapsed_ms": 2500}
```

### 7.3 SSE 事件定义

| Event | 说明 | 触发时机 |
|-------|------|----------|
| `token` | LLM 生成的单个 Token | LLM 流式输出时逐 Token 推送 |
| `tool_call` | MCP Tool 调用开始 | Graph Node 触发 Tool 调用时 |
| `tool_result` | MCP Tool 调用完成 | Tool 执行完毕返回结果时 |
| `graph_node` | Graph Node 执行状态 | 每个 Node 开始/完成时 |
| `error` | 错误信息 | 任何环节发生错误时 |
| `done` | 流式结束 | 整个 Graph 执行完毕时 |

### 7.4 前端 SSE 消费

```typescript
// frontend/src/composables/useSSE.ts

import { ref } from 'vue'

export function useSSE() {
  const isStreaming = ref(false)
  const content = ref('')
  const error = ref<string | null>(null)

  async function startStream(url: string, body: object, token: string) {
    isStreaming.value = true
    content.value = ''
    error.value = null

    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
      body: JSON.stringify(body),
    })

    const reader = response.body!.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      let currentEvent = ''
      for (const line of lines) {
        if (line.startsWith('event: ')) {
          currentEvent = line.slice(7).trim()
        } else if (line.startsWith('data: ')) {
          const data = JSON.parse(line.slice(6))
          if (currentEvent === 'token') {
            content.value += data.content
          } else if (currentEvent === 'error') {
            error.value = data.message
          } else if (currentEvent === 'done') {
            isStreaming.value = false
          }
        }
      }
    }
    isStreaming.value = false
  }

  return { isStreaming, content, error, startStream }
}
```

### 7.5 后端 SSE 实现

```python
# backend/api/v1/chat.py

import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_current_user
from backend.graph.manager import run_graph_stream
from backend.dto.chat import ChatRequest

router = APIRouter(prefix="/chat", tags=["对话"])


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user),
):
    """SSE 流式对话"""

    async def event_generator():
        async for event in run_graph_stream(
            user_id=current_user["user_id"],
            message=request.message,
        ):
            event_type = event["type"]
            event_data = json.dumps(event["data"], ensure_ascii=False)
            yield f"event: {event_type}\ndata: {event_data}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
```

---

## 8. API 版本管理

| 策略 | 说明 |
|------|------|
| 版本方式 | URL 路径版本（`/api/v1/`, `/api/v2/`） |
| 兼容性 | 主版本号变更时新增 `/api/v2/`，旧版本保留 6 个月 |
| 废弃通知 | 通过 Response Header `X-API-Deprecated: true` 通知 |
| 当前版本 | v1 |

---

## 9. 全局中间件

### 9.1 CORS 配置

```python
# backend/middleware/cors_middleware.py

from fastapi.middleware.cors import CORSMiddleware

def setup_cors(app):
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],  # Vite 开发服务器
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-API-Deprecated"],
    )
```

### 9.2 请求日志中间件

```python
# backend/middleware/log_middleware.py

import time
from fastapi import Request
from loguru import logger


async def log_middleware(request: Request, call_next):
    """记录每个请求的耗时和状态码"""
    start_time = time.time()
    response = await call_next(request)
    elapsed_ms = (time.time() - start_time) * 1000

    logger.info(
        f"{request.method} {request.url.path} "
        f"status={response.status_code} "
        f"elapsed={elapsed_ms:.0f}ms"
    )

    return response
```

---

## 10. FastAPI 应用入口

```python
# backend/main.py

from contextlib import asynccontextmanager
from fastapi import FastAPI
from loguru import logger

from backend.api.router import api_router
from backend.middleware.cors_middleware import setup_cors
from backend.middleware.log_middleware import log_middleware
from backend.core.database import engine
from backend.model.base import Base
from backend.settings import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    # 启动时：创建数据库表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("数据库表初始化完成")
    yield
    # 关闭时：释放资源
    await engine.dispose()
    logger.info("数据库连接已释放")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

# 注册中间件
setup_cors(app)
app.middleware("http")(log_middleware)

# 注册路由
app.include_router(api_router, prefix="/api/v1")


@app.get("/api/v1/health")
async def health_check():
    """健康检查（无需认证）"""
    return {"code": 0, "message": "ok"}
```

---

## 11. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 API 架构定义 |
