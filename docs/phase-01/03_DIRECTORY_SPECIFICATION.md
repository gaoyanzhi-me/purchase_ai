# 03 目录规范文档

> **文档版本:** v1.0
>
> **所属阶段:** Phase 01 — Architecture Foundation
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** 01_SYSTEM_ARCHITECTURE.md / 02_TECH_STACK.md
>
> **冻结原则:** 本文档定义的目录结构为最终版本，后续阶段不得新增或修改目录。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改目录结构。
严禁新增目录（除非本文档明确预留）。
严禁删除目录。
严禁移动文件到其他目录。
所有模块必须放置在本文档定义的目录中。
文件命名严格遵循本文档规范。
```

---

## 1. 文档目标

定义 Purchase AI Agent Platform 的完整目录结构，包括：

- 后端 Python 项目目录
- 前端 Vue3 项目目录
- 每个目录的职责与约束
- 文件命名规范
- 模块导入路径规范

---

## 2. 项目顶层目录

```text
PurchaseProject/
├── backend/                         # 后端 Python 项目
├── frontend/                        # 前端 Vue3 项目
├── docs/                            # 项目文档
│   ├── project_prompt.md            # 架构设计总纲
│   ├── 需求文档.md                   # 业务需求
│   ├── phase-01/                    # Phase 01 架构基础
│   ├── phase-02/                    # Phase 02 平台基础
│   ├── phase-03/                    # Phase 03 LangGraph
│   ├── phase-04/                    # Phase 04 MCP
│   ├── phase-05/                    # Phase 05 RAG
│   ├── phase-06/                    # Phase 06 前端
│   ├── phase-07/                    # Phase 07 部署
│   ├── phase-08/                    # Phase 08 开发规范
│   └── phase-09/                    # Phase 09 路线图
├── docker/                          # Docker 配置
│   ├── docker-compose.yml
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   └── nginx/
│       └── nginx.conf
├── .env                             # 环境变量（不提交 git）
├── .env.example                     # 环境变量模板（提交 git）
├── .gitignore
├── pyproject.toml                   # 后端依赖（顶层兼容 uv）
├── README.md
└── uv.lock
```

---

## 3. 后端目录结构

```text
backend/
├── main.py                          # FastAPI 应用入口
├── settings.py                      # 全局配置（读取 .env）
├── pyproject.toml                   # 后端依赖
│
├── api/                             # API 层
│   ├── __init__.py
│   ├── deps.py                      # 依赖注入（get_db / get_current_user）
│   ├── router.py                    # 全局路由注册
│   └── v1/                          # API v1 版本
│       ├── __init__.py
│       ├── auth.py                  # 认证接口
│       ├── user.py                  # 用户接口
│       ├── role.py                  # 角色接口
│       ├── permission.py            # 权限接口
│       ├── dashboard.py             # 仪表盘接口
│       ├── system.py                # 系统设置接口
│       ├── chat.py                  # 对话流式接口（SSE）
│       ├── document.py              # 文档上传接口
│       └── supplier.py              # 供应商接口
│
├── graph/                           # LangGraph 层
│   ├── __init__.py
│   ├── manager.py                   # LangGraph Manager（Main Graph 调度器）
│   ├── main_graph.py                # Main Graph 定义
│   ├── state.py                     # 全局 State 定义
│   └── sub_graphs/                  # Sub Graph 子图
│       ├── __init__.py
│       ├── requirement_graph.py     # 采购需求澄清 Graph
│       ├── supplier_graph.py        # 供应商评估 Graph
│       ├── contract_graph.py        # 三单匹配 Graph
│       └── qa_graph.py              # 智能问答 Graph
│
├── service/                         # Service 层（业务逻辑）
│   ├── __init__.py
│   ├── auth_service.py              # 认证服务
│   ├── user_service.py              # 用户服务
│   ├── role_service.py              # 角色服务
│   ├── permission_service.py        # 权限服务
│   ├── dashboard_service.py         # 仪表盘服务
│   ├── system_service.py            # 系统设置服务
│   ├── document_service.py          # 文档管理服务
│   └── supplier_service.py          # 供应商服务
│
├── repository/                      # Repository 层（数据访问）
│   ├── __init__.py
│   ├── base.py                      # Base Repository
│   ├── user_repo.py                 # 用户 Repository
│   ├── role_repo.py                 # 角色 Repository
│   ├── permission_repo.py           # 权限 Repository
│   ├── login_log_repo.py            # 登录日志 Repository
│   ├── system_config_repo.py        # 系统配置 Repository
│   ├── document_repo.py             # 文档 Repository
│   └── supplier_repo.py             # 供应商 Repository
│
├── model/                           # 数据模型层（SQLAlchemy ORM）
│   ├── __init__.py
│   ├── base.py                      # Base Model（DeclarativeBase）
│   ├── user.py                      # sys_user
│   ├── role.py                      # sys_role
│   ├── permission.py                # sys_permission
│   ├── role_permission.py           # sys_role_permission
│   ├── user_role.py                 # sys_user_role
│   ├── login_log.py                 # login_log
│   ├── system_config.py             # system_config
│   ├── document.py                  # document_info
│   └── supplier.py                  # supplier_info
│
├── dto/                             # 数据传输对象（Pydantic v2）
│   ├── __init__.py
│   ├── common.py                    # 通用 DTO（分页、响应）
│   ├── auth.py                      # 认证 DTO
│   ├── user.py                      # 用户 DTO
│   ├── role.py                      # 角色 DTO
│   ├── permission.py                # 权限 DTO
│   ├── dashboard.py                 # 仪表盘 DTO
│   ├── system.py                    # 系统设置 DTO
│   ├── chat.py                      # 对话 DTO
│   ├── document.py                  # 文档 DTO
│   └── supplier.py                  # 供应商 DTO
│
├── mcp/                             # MCP 工具层
│   ├── __init__.py
│   ├── gateway.py                   # MCP Gateway（Tool 注册与路由）
│   ├── base.py                      # Base MCP Tool 定义
│   ├── erp_mcp.py                   # ERP MCP
│   ├── srm_mcp.py                   # SRM MCP
│   ├── inventory_mcp.py             # Inventory MCP
│   ├── budget_mcp.py                # Budget MCP
│   ├── supplier_mcp.py              # Supplier MCP
│   ├── knowledge_mcp.py             # Knowledge MCP（RAG）
│   └── ocr_mcp.py                   # OCR MCP
│
├── rag/                             # RAG 管线
│   ├── __init__.py
│   ├── pipeline.py                  # RAG Pipeline 编排
│   ├── mineru.py                    # MinerU 文档解析
│   ├── chunker.py                   # Chunk 分割策略
│   ├── embedder.py                  # Embedding 向量化
│   ├── retriever.py                 # 混合检索
│   └── reranker.py                  # 重排序
│
├── prompt/                          # Prompt 模板目录
│   ├── __init__.py
│   ├── intent_router.txt            # 意图路由 Prompt
│   ├── requirement_clarify.txt      # 需求澄清 Prompt
│   ├── supplier_evaluate.txt        # 供应商评估 Prompt
│   ├── three_way_match.txt          # 三单匹配 Prompt
│   └── purchase_qa.txt              # 智能问答 Prompt
│
├── middleware/                       # 中间件
│   ├── __init__.py
│   ├── auth_middleware.py            # JWT 认证中间件
│   ├── rbac_middleware.py            # RBAC 鉴权中间件
│   ├── cors_middleware.py            # CORS 中间件
│   ├── rate_limit.py                 # 限流中间件
│   └── log_middleware.py             # 请求日志中间件
│
├── core/                             # 核心基础设施
│   ├── __init__.py
│   ├── database.py                   # MySQL 数据库连接
│   ├── redis.py                      # Redis 连接
│   ├── security.py                   # JWT + bcrypt 安全工具
│   ├── exceptions.py                 # 全局异常定义
│   ├── error_codes.py                # 错误码枚举
│   └── response.py                   # 统一响应格式
│
├── utils/                            # 工具模块（现有，保留）
│   ├── __init__.py
│   ├── client_base.py               # 客户端管理器基类
│   ├── ai_clients.py                # AI 模型客户端
│   ├── storage_clients.py           # 存储客户端
│   ├── embedding_util.py            # Embedding 工具
│   ├── milvus_util.py               # Milvus 工具
│   └── minio_util.py                # MinIO 工具
│
└── tests/                           # 测试
    ├── __init__.py
    ├── conftest.py                  # Pytest fixtures
    ├── test_auth.py
    ├── test_user.py
    ├── test_graph.py
    └── test_mcp.py
```

### 3.1 后端模块职责矩阵

| 目录 | 职责 | 允许操作 | 禁止操作 |
|------|------|----------|----------|
| `api/` | HTTP 接口定义，参数校验，调用 Service | 调用 Service | 调用 Repository、写 SQL、包含业务逻辑 |
| `graph/` | LangGraph 图编排，LLM 推理，流式输出 | 调用 MCP Tool、调用 Service | 调用 Repository、访问数据库 |
| `service/` | 业务逻辑编排，跨 Repository 事务 | 调用 Repository | 直接写 SQL |
| `repository/` | 数据库 CRUD 操作 | 执行 SQL（通过 SQLAlchemy） | 包含业务逻辑 |
| `model/` | ORM 映射定义 | 定义表结构、字段、关系 | 包含任何逻辑 |
| `dto/` | 请求/响应数据模型 | Pydantic 模型定义 | 包含业务逻辑 |
| `mcp/` | MCP Tool 定义与实现 | 调用外部系统、数据库 | 包含 Graph 编排逻辑 |
| `rag/` | RAG 管线实现 | 调用 Milvus、MinIO、Embedding | 包含业务逻辑 |
| `prompt/` | Prompt 模板文件 | 纯文本 Prompt | 包含 Python 代码 |
| `middleware/` | FastAPI 中间件 | 请求拦截、认证、日志 | 包含业务逻辑 |
| `core/` | 基础设施 | 数据库连接、缓存连接、异常定义 | 包含业务逻辑 |
| `utils/` | 工具函数 | 通用工具封装 | 包含业务逻辑 |

### 3.2 后端导入路径规范

```python
# 正确：使用完整包路径
from backend.api.v1.auth import router as auth_router
from backend.service.auth_service import AuthService
from backend.repository.user_repo import UserRepository
from backend.model.user import User
from backend.dto.auth import LoginRequest, LoginResponse
from backend.mcp.erp_mcp import ERPMCP
from backend.rag.retriever import HybridRetriever
from backend.core.database import get_db
from backend.core.exceptions import BusinessException
from backend.utils.ai_clients import AIClients

# 错误：使用相对导入（禁止）
# from ..service.auth_service import AuthService   # 禁止相对导入
# from . import router                              # 禁止
```

---

## 4. 前端目录结构

```text
frontend/
├── index.html                       # 入口 HTML
├── package.json
├── tsconfig.json
├── vite.config.ts
│
├── public/                           # 静态资源（不经过构建）
│   └── favicon.ico
│
└── src/
    ├── main.ts                      # Vue3 应用入口
    ├── App.vue                      # 根组件
    │
    ├── api/                         # API 请求层
    │   ├── index.ts                 # Axios 实例 + 拦截器
    │   ├── auth.ts                  # 认证 API
    │   ├── user.ts                  # 用户 API
    │   ├── role.ts                  # 角色 API
    │   ├── permission.ts            # 权限 API
    │   ├── dashboard.ts             # 仪表盘 API
    │   ├── system.ts                # 系统设置 API
    │   ├── chat.ts                  # 对话 SSE API
    │   ├── document.ts              # 文档 API
    │   └── supplier.ts              # 供应商 API
    │
    ├── router/                      # 路由
    │   └── index.ts                 # Vue Router 配置
    │
    ├── stores/                      # Pinia 状态管理
    │   ├── auth.ts                  # 认证状态
    │   ├── user.ts                  # 用户状态
    │   ├── chat.ts                  # 对话状态
    │   └── app.ts                   # 应用全局状态
    │
    ├── views/                       # 页面视图
    │   ├── login/
    │   │   └── LoginView.vue
    │   ├── dashboard/
    │   │   └── DashboardView.vue
    │   ├── chat/
    │   │   └── ChatView.vue
    │   ├── supplier/
    │   │   └── SupplierView.vue
    │   ├── document/
    │   │   └── DocumentView.vue
    │   ├── user/
    │   │   └── UserCenterView.vue
    │   └── system/
    │       └── SystemSettingsView.vue
    │
    ├── components/                  # 公共组件
    │   ├── layout/
    │   │   ├── AppLayout.vue        # 主布局
    │   │   ├── Sidebar.vue          # 侧边栏
    │   │   ├── Header.vue           # 顶栏
    │   │   └── Footer.vue           # 底栏
    │   ├── common/
    │   │   ├── LoadingSpinner.vue   # 加载动画
    │   │   ├── ErrorDisplay.vue     # 错误展示
    │   │   ├── EmptyState.vue       # 空状态
    │   │   └── Pagination.vue       # 分页
    │   ├── chat/
    │   │   ├── ChatContainer.vue    # 对话容器
    │   │   ├── ChatMessage.vue      # 消息气泡
    │   │   ├── ChatInput.vue        # 输入框
    │   │   └── StreamingText.vue    # 流式文本渲染
    │   └── markdown/
    │       └── MarkdownRenderer.vue # Markdown 渲染
    │
    ├── composables/                 # 组合式函数
    │   ├── useAuth.ts               # 认证逻辑
    │   ├── useSSE.ts                # SSE 流式消费
    │   ├── usePermission.ts         # 权限判断
    │   └── usePagination.ts         # 分页逻辑
    │
    ├── types/                       # TypeScript 类型定义
    │   ├── api.ts                   # API 响应类型
    │   ├── auth.ts                  # 认证类型
    │   ├── chat.ts                  # 对话类型
    │   ├── user.ts                  # 用户类型
    │   └── common.ts                # 通用类型
    │
    ├── utils/                       # 工具函数
    │   ├── request.ts               # Axios 封装
    │   ├── storage.ts               # localStorage / sessionStorage
    │   ├── format.ts                # 日期/数字格式化
    │   └── validator.ts             # 表单校验
    │
    └── styles/                      # 全局样式
        ├── variables.scss           # SCSS 变量
        ├── reset.scss               # 样式重置
        ├── global.scss              # 全局样式
        └── element-overrides.scss   # Element Plus 覆盖
```

### 4.1 前端文件命名规范

| 类型 | 命名格式 | 示例 |
|------|----------|------|
| Vue 组件 | PascalCase | `ChatMessage.vue` |
| TypeScript 模块 | camelCase | `useSSE.ts` |
| 类型定义 | camelCase | `chat.ts` |
| 样式文件 | kebab-case / camelCase | `variables.scss` / `global.scss` |

---

## 5. 文件命名规范

### 5.1 Python 文件

| 类型 | 命名格式 | 示例 |
|------|----------|------|
| 模块文件 | snake_case | `auth_service.py` |
| 测试文件 | test_snake_case | `test_auth.py` |
| Prompt 文件 | snake_case | `intent_router.txt` |

### 5.2 Python 类命名

| 类型 | 命名格式 | 示例 |
|------|----------|------|
| Model 类 | PascalCase | `User`, `Role` |
| Repository 类 | PascalCase + Repo | `UserRepo` |
| Service 类 | PascalCase + Service | `AuthService` |
| DTO 类 | PascalCase | `LoginRequest`, `LoginResponse` |
| Graph State | PascalCase + State | `MainGraphState`, `RequirementGraphState` |
| Exception 类 | PascalCase + Exception | `BusinessException`, `AuthException` |

### 5.3 Python 变量命名

| 类型 | 命名格式 | 示例 |
|------|----------|------|
| 模块级常量 | UPPER_SNAKE_CASE | `MAX_RETRY_COUNT` |
| 函数/方法 | snake_case | `get_user_by_id()` |
| 私有方法 | _snake_case | `_validate_token()` |
| 实例变量 | snake_case | `self.user_id` |

---

## 6. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整目录结构定义 |
