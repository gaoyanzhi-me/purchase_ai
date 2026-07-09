# 01 项目实施路线图

> **文档版本:** v1.0
>
> **所属阶段:** Phase 09 — Project Implementation Roadmap
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 ~ Phase 08 全部设计文档
>
> **冻结原则:** 本文档定义的开发阶段、里程碑、交付物、依赖关系和验收标准为最终版本，项目执行严格遵循。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁跳过任一阶段直接开发后续阶段。
严禁修改阶段开发顺序。
严禁在未完成前置阶段验收标准的情况下进入下一阶段。
严禁缩减任一阶段的测试要求。
严禁在未完成 Code Review 的情况下标记阶段完成。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台的完整项目实施路线图，包括：

- 总体时间线与迭代计划
- 每个阶段的具体开发任务、里程碑、交付物
- 阶段间依赖关系
- 验收标准与质量门禁
- 风险识别与应对策略
- 团队角色与资源分配

本文档是项目从设计进入开发的唯一执行依据。

---

## 2. 总体开发阶段概览

### 2.1 阶段总览

```mermaid
gantt
    title Purchase AI Agent Platform 项目实施路线图
    dateFormat  YYYY-MM-DD
    axisFormat  %m-%d

    section Phase 01 架构基础
    项目骨架搭建           :p01a, 2026-07-10, 5d
    数据库模型与迁移       :p01b, after p01a, 3d
    全局配置与异常体系     :p01c, after p01a, 2d

    section Phase 02 平台基础
    JWT 认证模块           :p02a, after p01c, 4d
    预置账号脚本           :p02b, after p02a, 1d

    section Phase 03 LangGraph
    Main Graph 实现        :p03a, after p02b, 5d
    Requirement Graph      :p03b, after p03a, 5d
    Supplier Graph         :p03c, after p03b, 5d
    ThreeWayMatch Graph    :p03d, after p03c, 5d

    section Phase 04 MCP
    MCP Gateway 实现       :p04a, after p03a, 3d
    ERP MCP Server         :p04b, after p04a, 3d
    SRM MCP Server         :p04c, after p04a, 3d
    Inventory MCP Server   :p04d, after p04a, 3d
    Budget MCP Server      :p04e, after p04a, 3d
    Supplier MCP Server    :p04f, after p04a, 3d

    section Phase 05 集成测试
    端到端集成测试         :p05a, after p03d, 5d
    性能优化               :p05b, after p05a, 3d

    section Phase 06 前端
    项目骨架与路由         :p06a, after p05a, 3d
    登录页面               :p06b, after p06a, 2d
    聊天页面               :p06c, after p06b, 5d
    SSE 流式集成           :p06d, after p06c, 3d
    文件上传               :p06e, after p06d, 3d

    section Phase 07 部署
    Docker 化              :p07a, after p06e, 3d
    部署脚本与 CI/CD       :p07b, after p07a, 3d
    HTTPS 与安全加固       :p07c, after p07b, 2d

    section Phase 08 上线
    预生产环境部署         :p08a, after p07c, 3d
    验收测试               :p08b, after p08a, 3d
    生产环境发布           :p08c, after p08b, 1d
```

### 2.2 阶段依赖关系

```mermaid
graph TD
    P01["Phase 01<br/>架构基础<br/>10天"] --> P02["Phase 02<br/>平台基础<br/>5天"]
    P01 --> P03["Phase 03<br/>LangGraph<br/>20天"]
    P01 --> P04["Phase 04<br/>MCP Platform<br/>18天"]
    P02 --> P03
    P03 --> P05["Phase 05<br/>集成测试<br/>8天"]
    P04 --> P05
    P03 --> P06["Phase 06<br/>前端<br/>16天"]
    P06 --> P07["Phase 07<br/>部署<br/>8天"]
    P05 --> P07
    P07 --> P08["Phase 08<br/>上线<br/>7天"]

    style P01 fill:#e8f5e9
    style P08 fill:#fce4ec
```

### 2.3 总体时间估算

| 阶段 | 名称 | 预估工期 | 并行可能 |
|------|------|----------|----------|
| Phase 01 | 架构基础 | 10 天 | 不可并行 |
| Phase 02 | 平台基础 | 5 天 | 不可并行 |
| Phase 03 | LangGraph | 20 天 | 与 Phase 04 可部分并行 |
| Phase 04 | MCP Platform | 18 天 | 与 Phase 03 可部分并行 |
| Phase 05 | 集成测试 | 8 天 | 不可并行 |
| Phase 06 | 前端 | 16 天 | 与 Phase 05 可并行 |
| Phase 07 | 部署 | 8 天 | 不可并行 |
| Phase 08 | 上线 | 7 天 | 不可并行 |
| **总计** | | **约 55-65 工作日** | |

---

## 3. Phase 01 — 架构基础

### 3.1 目标

搭建项目骨架，建立四层架构代码框架，完成数据库模型和基础配置。

### 3.2 开发任务

| 编号 | 任务 | 预估工时 | 前置任务 |
|------|------|----------|----------|
| P01-T01 | 创建项目目录结构 | 0.5d | — |
| P01-T02 | 实现 settings.py 全局配置 | 1d | P01-T01 |
| P01-T03 | 实现 Base Model + 所有 Model | 2d | P01-T02 |
| P01-T04 | 实现 BaseRepository + 所有 Repository | 2d | P01-T03 |
| P01-T05 | 实现全局异常体系（ErrorCodes + AppException） | 1d | P01-T01 |
| P01-T06 | 实现 Loguru 日志配置 | 0.5d | P01-T02 |
| P01-T07 | 实现 FastAPI App 工厂（create_app） | 1d | P01-T05, P01-T06 |
| P01-T08 | 实现全局异常处理器 | 0.5d | P01-T05, P01-T07 |
| P01-T09 | 编写单元测试（Repository + Config + Exception） | 1d | P01-T04, P01-T08 |
| P01-T10 | 数据库 Migration（Alembic 初始化 + 首次迁移） | 0.5d | P01-T03 |

### 3.3 交付物

```text
backend/
├── main.py                          # FastAPI 入口
├── settings.py                      # 全局配置
├── exceptions.py                    # 异常体系
├── model/
│   ├── __init__.py
│   ├── base.py                      # Base Model
│   ├── user.py                      # User Model
│   ├── session.py                   # Session Model
│   └── memory.py                    # Memory Model
├── repository/
│   ├── __init__.py
│   ├── base.py                      # BaseRepository
│   ├── user_repository.py
│   ├── session_repository.py
│   └── memory_repository.py
├── migrations/                      # Alembic 迁移文件
├── tests/
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_settings.py
│   │   ├── test_exceptions.py
│   │   └── repository/
│   │       └── test_base_repository.py
```

### 3.4 验收标准

```text
[ ] 1. `uv run uvicorn main:app` 启动成功，无报错
[ ] 2. 访问 http://localhost:8000/docs 可见 Swagger UI
[ ] 3. 访问 /api/v1/health 返回 {"status": "ok"}
[ ] 4. 所有 Repository 单元测试通过（pytest tests/unit/repository/）
[ ] 5. 数据库 Migration 可成功执行（alembic upgrade head）
[ ] 6. 日志正常输出到控制台和文件
[ ] 7. ruff check + ruff format --check + mypy 全部通过
[ ] 8. 全局异常处理器可正确拦截 AppException 并返回标准 JSON
```

---

## 4. Phase 02 — 平台基础（Auth）

### 4.1 目标

实现 JWT 认证体系，包括登录、Token 刷新、Token 验证中间件。

### 4.2 开发任务

| 编号 | 任务 | 预估工时 | 前置任务 |
|------|------|----------|----------|
| P02-T01 | 实现 JWT 工具函数（生成/验证/刷新） | 1d | Phase 01 |
| P02-T02 | 实现密码哈希工具（bcrypt） | 0.5d | Phase 01 |
| P02-T03 | 实现 AuthService（登录/刷新逻辑） | 1d | P02-T01, P02-T02 |
| P02-T04 | 实现 Auth DTO（LoginRequest / TokenResponse） | 0.5d | Phase 01 |
| P02-T05 | 实现 Auth API 路由（POST /auth/login, POST /auth/refresh） | 0.5d | P02-T03, P02-T04 |
| P02-T06 | 实现 JWT 认证中间件（Depends） | 0.5d | P02-T01 |
| P02-T07 | 编写预置账号数据脚本（seed_data.py） | 0.5d | Phase 01 |
| P02-T08 | 编写 Auth 单元测试 + API 集成测试 | 1d | P02-T05, P02-T06 |

### 4.3 交付物

```text
backend/
├── utils/
│   ├── jwt.py                       # JWT 生成/验证
│   └── password.py                  # 密码哈希
├── dto/
│   └── auth_dto.py                  # LoginRequest / TokenResponse / RefreshRequest
├── service/
│   └── auth_service.py              # AuthService
├── api/
│   ├── __init__.py
│   ├── deps.py                      # get_current_user 依赖
│   └── v1/
│       ├── __init__.py
│       └── auth.py                  # Auth 路由
├── scripts/
│   └── seed_data.py                 # 预置账号脚本
└── tests/
    ├── unit/
    │   ├── utils/
    │   │   ├── test_jwt.py
    │   │   └── test_password.py
    │   └── service/
    │       └── test_auth_service.py
    └── integration/
        └── api/
            └── test_auth_api.py
```

### 4.4 验收标准

```text
[ ] 1. POST /api/v1/auth/login 输入正确凭证 → 返回 access_token + refresh_token
[ ] 2. POST /api/v1/auth/login 输入错误凭证 → 返回 401 + AUTH_INVALID_CREDENTIALS
[ ] 3. POST /api/v1/auth/refresh 输入有效 refresh_token → 返回新 access_token
[ ] 4. POST /api/v1/auth/refresh 输入过期 refresh_token → 返回 401
[ ] 5. 不传 Token 访问受保护端 → 返回 401
[ ] 6. 传无效 Token 访问受保护端 → 返回 401
[ ] 7. 传过期 Token 访问受保护端 → 返回 401 + AUTH_TOKEN_EXPIRED
[ ] 8. Access Token 在配置时间内过期
[ ] 9. 所有单元测试和集成测试通过
[ ] 10. 预置账号脚本可重复执行且幂等
```

---

## 5. Phase 03 — LangGraph

### 5.1 目标

实现 LangGraph Multi Graph 架构，包括 Main Graph 调度层和 3 个 Sub Graph 业务层。

### 5.2 开发任务

#### 5.2.1 Main Graph

| 编号 | 任务 | 预估工时 | 前置任务 |
|------|------|----------|----------|
| P03-T01 | 实现 Prompt Loader（Jinja2） | 1d | Phase 01 |
| P03-T02 | 实现 Prompt 模板（intent_router） | 0.5d | P03-T01 |
| P03-T03 | 实现 GraphManager（图注册/调度） | 1d | Phase 01 |
| P03-T04 | 实现 Main Graph State + 节点 | 2d | P03-T03 |
| P03-T05 | 实现 Main Graph Streaming + Checkpoint | 1d | P03-T04 |
| P03-T06 | 实现 Main Graph Memory 管理 | 1d | P03-T04 |
| P03-T07 | 实现 Chat API（POST /chat/stream SSE） | 1d | P03-T05 |
| P03-T08 | 实现 Session API（CRUD） | 1d | Phase 02 |
| P03-T09 | 编写 Main Graph 集成测试 | 1d | P03-T07 |

#### 5.2.2 Requirement Graph

| 编号 | 任务 | 预估工时 | 前置任务 |
|------|------|----------|----------|
| P03-T10 | 实现 Requirement State | 0.5d | P03-T03 |
| P03-T11 | 实现 Prompt 模板（requirement_clarify / context_analysis / result_summary） | 1d | P03-T01 |
| P03-T12 | 实现 Requirement Graph 节点 | 2d | P03-T10, P03-T11 |
| P03-T13 | 实现 Requirement Graph Streaming + Retry | 1d | P03-T12 |
| P03-T14 | 编写 Requirement Graph 集成测试 | 1d | P03-T13 |

#### 5.2.3 Supplier Graph

| 编号 | 任务 | 预估工时 | 前置任务 |
|------|------|----------|----------|
| P03-T15 | 实现 Supplier State | 0.5d | P03-T03 |
| P03-T16 | 实现 Prompt 模板（supplier_search / supplier_evaluate / supplier_compare） | 1d | P03-T01 |
| P03-T17 | 实现 Supplier Graph 节点 | 2d | P03-T15, P03-T16 |
| P03-T18 | 实现 Supplier Graph Streaming + Retry | 1d | P03-T17 |
| P03-T19 | 编写 Supplier Graph 集成测试 | 1d | P03-T18 |

#### 5.2.4 ThreeWayMatch Graph

| 编号 | 任务 | 预估工时 | 前置任务 |
|------|------|----------|----------|
| P03-T20 | 实现 ThreeWayMatch State | 0.5d | P03-T03 |
| P03-T21 | 实现 Prompt 模板（document_parse / field_extract / match_compare / discrepancy_report） | 1d | P03-T01 |
| P03-T22 | 实现文件上传与解析（pdfplumber + Qwen-VL） | 1.5d | Phase 01 |
| P03-T23 | 实现 ThreeWayMatch Graph 节点 | 2d | P03-T20, P03-T21 |
| P03-T24 | 实现 ThreeWayMatch Graph Streaming + Retry | 1d | P03-T23 |
| P03-T25 | 编写 ThreeWayMatch Graph 集成测试 | 1d | P03-T24 |

### 5.3 交付物

```text
backend/
├── prompt/
│   ├── __init__.py
│   ├── loader.py
│   ├── main_graph/
│   │   ├── intent_router_system.j2
│   │   └── intent_router_user.j2
│   ├── requirement_graph/
│   │   ├── context_analysis_system.j2
│   │   ├── requirement_clarify_system.j2
│   │   ├── requirement_clarify_user.j2
│   │   ├── result_summary_system.j2
│   │   └── result_summary_user.j2
│   ├── supplier_graph/
│   │   ├── supplier_search_system.j2
│   │   ├── supplier_evaluate_system.j2
│   │   ├── supplier_evaluate_user.j2
│   │   ├── supplier_compare_system.j2
│   │   └── supplier_compare_user.j2
│   ├── three_way_match_graph/
│   │   ├── document_parse_system.j2
│   │   ├── field_extract_system.j2
│   │   ├── field_extract_user.j2
│   │   ├── match_compare_system.j2
│   │   ├── match_compare_user.j2
│   │   ├── discrepancy_report_system.j2
│   │   └── discrepancy_report_user.j2
│   └── common/
│       ├── persona.j2
│       ├── format_instruction.j2
│       └── safety_guard.j2
├── graph/
│   ├── __init__.py
│   ├── manager.py                  # GraphManager
│   ├── state.py                    # 共享 State 定义
│   ├── main_graph.py               # Main Graph
│   ├── requirement_graph.py        # Requirement Sub Graph
│   ├── supplier_graph.py           # Supplier Sub Graph
│   └── three_way_match_graph.py    # ThreeWayMatch Sub Graph
├── api/v1/
│   ├── chat.py                     # POST /chat/stream (SSE)
│   └── session.py                  # Session CRUD
└── tests/
    └── integration/
        └── graph/
            ├── test_main_graph.py
            ├── test_requirement_graph.py
            ├── test_supplier_graph.py
            └── test_three_way_match_graph.py
```

### 5.4 验收标准

```text
[ ] 1. Main Graph 正确路由到对应的 Sub Graph
[ ] 2. 对话消息通过 SSE 流式输出到客户端
[ ] 3. Checkpoint 正确保存到 Redis（重启后可从断点恢复）
[ ] 4. Memory 正确记录最近 5 条对话摘要
[ ] 5. Requirement Graph 能正确澄清采购需求
[ ] 6. Supplier Graph 能正确搜索和评估供应商
[ ] 7. ThreeWayMatch Graph 能解析文件并进行三单匹配
[ ] 8. 文件解析：PDF 文本提取正确、Qwen-VL 字段提取准确
[ ] 9. MCP 调用失败时触发 3 次重试
[ ] 10. 所有 Graph 集成测试通过
[ ] 11. 所有 Prompt 模板可成功渲染且变量校验正确
```

---

## 6. Phase 04 — MCP Platform

### 6.1 目标

实现 MCP Gateway 和 5 个 MCP Server（ERP / SRM / Inventory / Budget / Supplier）。

### 6.2 开发任务

| 编号 | 任务 | 预估工时 | 前置任务 |
|------|------|----------|----------|
| P04-T01 | 实现 MCP Gateway（注册/发现/调用/重试/超时） | 2d | Phase 01 |
| P04-T02 | 实现 ERP MCP Server（产品查询/采购订单 CRUD） | 2d | P04-T01 |
| P04-T03 | 实现 SRM MCP Server（供应商搜索/评估/关系管理） | 2d | P04-T01 |
| P04-T04 | 实现 Inventory MCP Server（库存查询/入库单） | 2d | P04-T01 |
| P04-T05 | 实现 Budget MCP Server（预算查询/占用/释放） | 2d | P04-T01 |
| P04-T06 | 实现 Supplier MCP Server（供应商信息/资质/历史） | 2d | P04-T01 |
| P04-T07 | 实现 MCP Tool Schema 定义（所有 Tool 的 Input/Output） | 2d | P04-T02~P04-T06 |
| P04-T08 | 编写 MCP Gateway 集成测试 | 1d | P04-T01 |
| P04-T09 | 编写各 MCP Server 单元测试 | 3d | P04-T02~P04-T06 |

### 6.3 交付物

```text
backend/
├── mcp/
│   ├── __init__.py
│   ├── gateway.py                  # MCP Gateway
│   ├── base.py                     # MCP Server 基类
│   ├── erp_server.py               # ERP MCP Server
│   ├── srm_server.py               # SRM MCP Server
│   ├── inventory_server.py         # Inventory MCP Server
│   ├── budget_server.py            # Budget MCP Server
│   ├── supplier_server.py          # Supplier MCP Server
│   └── schemas/                    # Tool Schema 定义
│       ├── __init__.py
│       ├── erp_schemas.py
│       ├── srm_schemas.py
│       ├── inventory_schemas.py
│       ├── budget_schemas.py
│       └── supplier_schemas.py
└── tests/
    ├── unit/mcp/
    │   ├── test_erp_server.py
    │   ├── test_srm_server.py
    │   ├── test_inventory_server.py
    │   ├── test_budget_server.py
    │   └── test_supplier_server.py
    └── integration/mcp/
        └── test_mcp_gateway.py
```

### 6.4 验收标准

```text
[ ] 1. MCP Gateway 正确注册 5 个 MCP Server
[ ] 2. MCP Gateway list_all_tools() 返回所有 Tool 列表
[ ] 3. MCP Gateway call_tool() 正确转发调用
[ ] 4. ERP MCP: query_products / create_purchase_order 功能正确
[ ] 5. SRM MCP: search_suppliers / evaluate_supplier 功能正确
[ ] 6. Inventory MCP: query_inventory / get_receiving_report 功能正确
[ ] 7. Budget MCP: query_budget / reserve_budget 功能正确
[ ] 8. Supplier MCP: get_supplier_info / get_supplier_history 功能正确
[ ] 9. 未知 Tool 调用抛出明确异常
[ ] 10. MCP 超时处理正确（30s 超时 + 3 次重试）
[ ] 11. MCP 调用日志完整记录
[ ] 12. 所有 MCP 测试通过
```

---

## 7. Phase 05 — 集成测试与优化

### 7.1 目标

完成端到端集成测试，确保所有模块协同工作，进行性能优化。

### 7.2 开发任务

| 编号 | 任务 | 预估工时 | 前置任务 |
|------|------|----------|----------|
| P05-T01 | 编写完整对话流程 E2E 测试 | 2d | Phase 03, Phase 04 |
| P05-T02 | 编写异常场景集成测试 | 1d | Phase 03, Phase 04 |
| P05-T03 | 性能测试（并发/响应时间） | 1d | P05-T01 |
| P05-T04 | 数据库查询优化（N+1 / 索引） | 1d | P05-T03 |
| P05-T05 | Redis 缓存策略优化 | 1d | P05-T03 |
| P05-T06 | LLM 调用优化（Token 预算 / Prompt 精简） | 1d | P05-T03 |
| P05-T07 | 修复集成测试中发现的问题 | 1d | P05-T01, P05-T02 |

### 7.3 验收标准

```text
[ ] 1. 完整对话流程 E2E 测试通过（登录 → 创建会话 → 发送消息 → 接收 SSE）
[ ] 2. 异常场景测试通过（网络中断/超时/数据库断开/LLM 返回异常）
[ ] 3. 单次对话请求平均响应时间 < 3s
[ ] 4. 并发 10 用户同时对话无异常
[ ] 5. 数据库查询无 N+1 问题
[ ] 6. Redis 缓存的 Checkpoint / Session 数据有合理过期时间
[ ] 7. LLM Token 消耗在预算范围内
[ ] 8. 整体代码覆盖率 >= 85%（后端）>= 80%（前端）
```

---

## 8. Phase 06 — 前端

### 8.1 目标

使用 Vue3 + TypeScript + Element Plus 实现完整前端，包括登录页、聊天页、文件上传。

### 8.2 开发任务

| 编号 | 任务 | 预估工时 | 前置任务 |
|------|------|----------|----------|
| P06-T01 | 初始化 Vite + Vue3 + Element Plus 项目 | 0.5d | — |
| P06-T02 | 配置 Vue Router（登录/聊天） | 0.5d | P06-T01 |
| P06-T03 | 配置 Pinia（auth / chat stores） | 1d | P06-T01 |
| P06-T04 | 实现 Axios 封装（拦截器 / Token 自动刷新） | 1d | Phase 02 |
| P06-T05 | 实现 SSE 客户端工具 | 1d | Phase 03 |
| P06-T06 | 实现登录页面 | 2d | P06-T03, P06-T04 |
| P06-T07 | 实现聊天页面布局（侧边栏 / 消息区 / 输入区） | 2d | P06-T03 |
| P06-T08 | 实现消息气泡组件（Markdown 渲染 / 流式更新） | 2d | P06-T05, P06-T07 |
| P06-T09 | 实现会话管理（新建/切换/删除会话） | 1d | P06-T04 |
| P06-T10 | 实现文件上传组件（拖拽 + 进度条） | 1d | P06-T04 |
| P06-T11 | 实现 Loading / Error / Empty 状态 | 1d | P06-T07 |
| P06-T12 | 编写前端组件测试 + E2E 测试 | 2d | P06-T06 ~ P06-T11 |
| P06-T13 | 响应式适配 + 样式优化 | 1d | P06-T11 |

### 8.3 交付物

```text
frontend/
├── src/
│   ├── main.ts
│   ├── App.vue
│   ├── router/
│   │   └── index.ts
│   ├── stores/
│   │   ├── auth.ts
│   │   └── chat.ts
│   ├── utils/
│   │   ├── api.ts                  # Axios 封装
│   │   └── sse.ts                  # SSE 客户端
│   ├── views/
│   │   ├── LoginView.vue
│   │   └── ChatView.vue
│   ├── components/
│   │   ├── ChatPanel.vue
│   │   ├── ChatInput.vue
│   │   ├── MessageBubble.vue
│   │   ├── SessionList.vue
│   │   ├── FileUpload.vue
│   │   ├── LoadingState.vue
│   │   ├── ErrorState.vue
│   │   └── EmptyState.vue
│   └── __tests__/
│       ├── components/
│       ├── views/
│       ├── stores/
│       └── utils/
├── e2e/
│   ├── login.spec.ts
│   ├── chat.spec.ts
│   └── file-upload.spec.ts
```

### 8.4 验收标准

```text
[ ] 1. 登录页面：输入凭证 → 登录成功跳转聊天页
[ ] 2. 登录页面：错误凭证 → 显示错误提示
[ ] 3. 登录页面：未登录访问 /chat → 重定向到 /login
[ ] 4. 聊天页面：左侧会话列表，右侧消息区 + 输入框
[ ] 5. 聊天页面：发送消息 → SSE 流式接收 → Markdown 渲染
[ ] 6. 聊天页面：新建会话 → 清空消息区 → 开始新对话
[ ] 7. 聊天页面：切换会话 → 加载历史消息
[ ] 8. 文件上传：支持拖拽上传 → 显示上传进度
[ ] 9. 空状态：无消息时显示引导文案
[ ] 10. 错误状态：API 失败时显示友好错误提示
[ ] 11. Loading 状态：请求中显示骨架屏/Loading 动画
[ ] 12. Token 过期自动刷新，无需用户重新登录
[ ] 13. 响应式布局：PC 端完整布局、移动端适配
[ ] 14. 所有组件测试和 E2E 测试通过
```

---

## 9. Phase 07 — 部署

### 9.1 目标

完成 Docker 化，编写部署脚本，配置 CI/CD 管线，搭建 HTTPS。

### 9.2 开发任务

| 编号 | 任务 | 预估工时 | 前置任务 |
|------|------|----------|----------|
| P07-T01 | 编写 Dockerfile.backend（多阶段构建） | 1d | Phase 05 |
| P07-T02 | 编写 Dockerfile.frontend（Nginx + 静态资源） | 0.5d | Phase 06 |
| P07-T03 | 编写 docker-compose.yml（backend + frontend + MySQL + Redis） | 1d | P07-T01, P07-T02 |
| P07-T04 | 编写 Nginx 配置文件（反向代理 / Gzip / 缓存） | 0.5d | P07-T03 |
| P07-T05 | 编写部署脚本（一键部署 / 升级 / 回滚） | 1d | P07-T03 |
| P07-T06 | 配置 HTTPS（Let's Encrypt / 自签证书） | 1d | P07-T04 |
| P07-T07 | 编写 CI/CD 配置文件（GitHub Actions / GitLab CI） | 1d | P07-T05 |
| P07-T08 | 编写运维手册（备份/恢复/监控/日志） | 1d | P07-T03 |
| P07-T09 | 部署测试（完整部署流程验证） | 1d | P07-T05 ~ P07-T08 |

### 9.3 交付物

```text
docker/
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.frontend
├── nginx/
│   └── nginx.conf
├── scripts/
│   ├── deploy.sh                   # 一键部署
│   ├── upgrade.sh                  # 版本升级
│   ├── rollback.sh                 # 回滚
│   ├── backup.sh                   # 数据备份
│   └── restore.sh                  # 数据恢复
└── certs/
    └── .gitkeep

.github/workflows/
├── ci.yml                          # PR 检查
└── deploy.yml                      # 部署
```

### 9.4 验收标准

```text
[ ] 1. `docker compose up -d` 一键启动所有服务
[ ] 2. Backend 容器健康检查通过
[ ] 3. Frontend 容器 Nginx 正常响应
[ ] 4. MySQL 容器数据持久化（Volume 挂载）
[ ] 5. Redis 容器缓存持久化
[ ] 6. Nginx 反向代理正确转发 API 请求
[ ] 7. HTTPS 证书正确配置（浏览器绿锁）
[ ] 8. 部署脚本可成功部署到目标服务器
[ ] 9. 升级脚本可无中断升级（或中断 < 30s）
[ ] 10. 回滚脚本可恢复到上一个版本
[ ] 11. 备份脚本可正确备份 MySQL 数据
[ ] 12. CI/CD 管线：PR → Lint → Test → Build → Deploy
[ ] 13. 运维手册覆盖所有日常操作场景
```

---

## 10. Phase 08 — 上线

### 10.1 目标

部署到预生产环境，完成验收测试，发布到生产环境。

### 10.2 开发任务

| 编号 | 任务 | 预估工时 | 前置任务 |
|------|------|----------|----------|
| P08-T01 | 预生产环境搭建（与生产环境一致） | 1d | Phase 07 |
| P08-T02 | 预生产环境验收测试 | 2d | P08-T01 |
| P08-T03 | 问题修复（基于验收测试反馈） | 1d | P08-T02 |
| P08-T04 | 生产环境部署 | 1d | P08-T03 |
| P08-T05 | 生产环境冒烟测试 | 1d | P08-T04 |
| P08-T06 | 上线报告 & 文档归档 | 1d | P08-T05 |

### 10.3 验收标准

```text
[ ] 1. 预生产环境与生产环境配置一致（除 API Key / 密码）
[ ] 2. 预生产环境通过完整验收测试
[ ] 3. 生产环境部署成功，所有服务健康
[ ] 4. 生产环境冒烟测试通过（核心流程）
[ ] 5. 监控告警配置完成
[ ] 6. 数据备份策略验证通过
[ ] 7. 上线报告编写完成
[ ] 8. 项目文档归档至 docs/ 目录
```

---

## 11. 风险管理

### 11.1 风险识别

| 风险 ID | 风险描述 | 影响 | 概率 | 等级 | 应对策略 |
|---------|----------|------|------|------|----------|
| R01 | LLM API（DeepSeek）不稳定或调用受限 | 高 | 中 | 🔴 | 1. 重试+降级方案 2. 预设 Fallback 响应 |
| R02 | MCP Server 外部依赖不可用 | 中 | 中 | 🟡 | Mock 数据兜底 + 明确错误提示 |
| R03 | 文件解析（Qwen-VL）准确率不达预期 | 中 | 中 | 🟡 | 1. pdfplumber 文本提取降级 2. 人工复核入口 |
| R04 | 前端 SSE 流式输出浏览器兼容性 | 低 | 低 | 🟢 | 降级为轮询方式 |
| R05 | 数据库性能瓶颈 | 中 | 低 | 🟢 | 索引优化 + Redis 缓存 |
| R06 | 技术人员变动 | 高 | 低 | 🟡 | 文档完整 + 知识传递 + 代码注释 |
| R07 | 需求范围蔓延 | 中 | 中 | 🟡 | 冻结 Phase 05 已定义的边界 |

### 11.2 风险应对原则

```text
1. 所有风险必须在阶段开始前评估
2. 🔴 高风险 → 必须有缓解方案，阶段开始前验证
3. 🟡 中风险 → 跟踪监控，阶段进行中确认无影响
4. 🟢 低风险 → 接受，记录在案
5. 每阶段结束时更新风险状态
```

---

## 12. 团队与资源

### 12.1 建议团队配置

| 角色 | 人数 | 职责 |
|------|------|------|
| 后端开发 | 1-2 | Phase 01/02/03/04/05/07 后端实现 |
| 前端开发 | 1 | Phase 06 前端实现 |
| DevOps | 0.5（兼职） | Phase 07/08 部署与运维 |
| 测试 | 0.5（兼职） | 各阶段测试编写与执行 |

### 12.2 关键资源

| 资源 | 说明 | 获取方式 |
|------|------|----------|
| DeepSeek API Key | LLM 调用 | 硅基流动平台注册 |
| Qwen-VL API Key | 文件字段提取 | 硅基流动平台注册 |
| MySQL 8 实例 | 数据库 | Docker 本地 / 云服务 |
| Redis 7 实例 | 缓存 | Docker 本地 / 云服务 |
| 服务器 | 部署环境 | 云服务器（2C4G 起步） |
| 域名 | HTTPS 配置 | 域名注册商 |

---

## 13. 里程碑清单

| 里程碑 | 阶段 | 日期（预估） | 标志 |
|--------|------|-------------|------|
| M1 — 项目骨架完成 | Phase 01 结束 | Week 2 | 四层架构可运行 |
| M2 — 认证体系就绪 | Phase 02 结束 | Week 3 | JWT 登录可用 |
| M3 — AI 核心就绪 | Phase 03 结束 | Week 7 | Main + 3 Sub Graph 可运行 |
| M4 — MCP 平台就绪 | Phase 04 结束 | Week 7 | 5 个 MCP Server 可调用 |
| M5 — 集成测试通过 | Phase 05 结束 | Week 9 | E2E 测试全部通过 |
| M6 — 前端就绪 | Phase 06 结束 | Week 11 | 前端页面完整可用 |
| M7 — 可部署 | Phase 07 结束 | Week 13 | Docker 一键部署 |
| M8 — 上线 | Phase 08 结束 | Week 14 | 生产环境运行 |

---

## 14. 迭代计划（Sprint 规划）

### 14.1 Sprint 划分

| Sprint | 对应阶段 | 周数 | 核心目标 |
|--------|----------|------|----------|
| Sprint 1 | Phase 01 | Week 1-2 | 项目骨架 + 数据库模型 + 配置 |
| Sprint 2 | Phase 02 | Week 3 | JWT 认证 + 预置账号 |
| Sprint 3 | Phase 03 (Main + Req) | Week 4-5 | Main Graph + Requirement Graph |
| Sprint 4 | Phase 03 (Sup + 3WM) | Week 6-7 | Supplier Graph + ThreeWayMatch Graph |
| Sprint 5 | Phase 04 | Week 5-7 | MCP Gateway + 5 Server（与 S3/S4 并行） |
| Sprint 6 | Phase 05 | Week 8-9 | 集成测试 + 性能优化 |
| Sprint 7 | Phase 06 | Week 9-11 | 前端全功能开发 |
| Sprint 8 | Phase 07 | Week 12-13 | Docker + CI/CD + 部署脚本 |
| Sprint 9 | Phase 08 | Week 14 | 预生产验证 + 生产发布 |

---

## 15. Mermaid 阶段进度总览

```mermaid
graph LR
    subgraph "第 1-2 周"
        S1["Sprint 1<br/>Phase 01<br/>架构基础"]
    end

    subgraph "第 3 周"
        S2["Sprint 2<br/>Phase 02<br/>认证体系"]
    end

    subgraph "第 4-5 周"
        S3["Sprint 3<br/>Phase 03a<br/>Main + Req Graph"]
    end

    subgraph "第 6-7 周"
        S4["Sprint 4<br/>Phase 03b<br/>Sup + 3WM Graph"]
    end

    subgraph "第 5-7 周（并行）"
        S5["Sprint 5<br/>Phase 04<br/>MCP Platform"]
    end

    subgraph "第 8-9 周"
        S6["Sprint 6<br/>Phase 05<br/>集成测试"]
    end

    subgraph "第 9-11 周"
        S7["Sprint 7<br/>Phase 06<br/>前端"]
    end

    subgraph "第 12-13 周"
        S8["Sprint 8<br/>Phase 07<br/>部署"]
    end

    subgraph "第 14 周"
        S9["Sprint 9<br/>Phase 08<br/>上线"]
    end

    S1 --> S2 --> S3 --> S4 --> S6
    S3 --> S5
    S5 --> S6
    S6 --> S7 --> S8 --> S9

    style S1 fill:#e8f5e9
    style S9 fill:#fce4ec
```

---

## 16. 版本发布计划

| 版本 | 包含内容 | 发布类型 |
|------|----------|----------|
| v0.1.0-alpha | Phase 01 + 02（骨架 + Auth） | 内部 Preview |
| v0.2.0-alpha | Phase 03 + 04（Graph + MCP） | 内部测试 |
| v0.3.0-beta | Phase 05 + 06（集成测试 + 前端） | 内部 Beta |
| v0.9.0-rc | Phase 07（部署就绪） | Release Candidate |
| v1.0.0 | Phase 08（生产上线） | 正式发布 |

---

## 17. 禁止事项

```
严禁跳过任一 Sprint 直接开发后续 Sprint。
严禁在未完成当前 Sprint 验收标准时标记完成。
严禁缩减测试时间和覆盖范围以追赶进度。
严禁在未经过 Code Review 的情况下合入代码。
严禁在预生产环境未验证通过的情况下部署到生产。
严禁修改已冻结阶段的架构设计。
严禁未经风险评估引入新的外部依赖。
```

---

## 18. AI Coding Constraints

```
所有阶段开发任务必须按本文档定义的顺序执行。
每个阶段的验收标准必须在进入下一阶段前全部满足。
文档定义的交付物清单为最小交付集，不得删减。
Sprint 时间估算为建议值，实际以验收标准达成为准。
版本发布计划中的版本号对应关系必须严格遵循。
风险管理表中的应对策略必须在相应阶段实施。
```
