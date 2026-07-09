# 01 系统架构文档

> **文档版本:** v1.0
>
> **所属阶段:** Phase 01 — Architecture Foundation
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** 无
>
> **后续文档:** 02_TECH_STACK.md / 03_DIRECTORY_SPECIFICATION.md / 04_CODING_SPECIFICATION.md / 05_DATABASE_ARCHITECTURE.md / 06_API_ARCHITECTURE.md

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改目录结构。
严禁新增技术栈。
严禁新增数据库。
严禁新增缓存。
严禁新增 Graph。
严禁新增 Tool。
严禁新增 Prompt。
严禁新增 Repository。
严禁新增 Service。
严禁新增 DTO。
严禁新增配置文件。

所有实现完全依据文档。
文档是唯一代码生成规范。
```

---

## 1. 文档目标

定义 **Purchase AI Agent Platform** 的完整系统架构。

内容包括：

- 四层架构分层设计
- Main Graph 与 Sub Graph 调度机制
- MCP 工具调用体系
- RAG 检索增强生成管线
- 数据存储架构（MySQL / Redis / Milvus / MinIO）
- 前后端通信协议（RESTful + SSE）
- 网络拓扑与部署视图

AI 依据本文档可生成完整项目骨架及模块间调用代码。

---

## 2. 系统架构总览

### 2.1 四层架构

```mermaid
graph TB
    subgraph "Presentation Layer 表现层"
        VUE["Vue3 + Element Plus<br/>SPA 单页应用"]
        SSE_CLIENT["SSE Client<br/>流式响应接收"]
    end

    subgraph "Gateway Layer 网关层"
        FASTAPI["FastAPI Gateway<br/>RESTful API + SSE"]
        AUTH["JWT Auth Middleware"]
        RBAC_MID["RBAC Permission Middleware"]
        CORS["CORS Middleware"]
        RATE_LIMIT["Rate Limiter"]
    end

    subgraph "AI Orchestration Layer AI 编排层"
        LANGGRAPH_MGR["LangGraph Manager<br/>Multi Graph 调度器"]
        MAIN_GRAPH["Main Graph<br/>Session / Intent Router / Streaming"]
        SUB1["Requirement Graph<br/>采购需求澄清"]
        SUB2["Supplier Graph<br/>供应商综合评估"]
        SUB3["Contract Graph<br/>三单匹配"]
        SUB4["QA Graph<br/>采购智能问答"]
    end

    subgraph "Infrastructure Layer 基础设施层"
        MCP_GATEWAY["MCP Gateway<br/>Tool 注册与调用"]
        MCP1["ERP MCP"]
        MCP2["SRM MCP"]
        MCP3["Inventory MCP"]
        MCP4["Budget MCP"]
        MCP5["Supplier MCP"]
        MCP6["Knowledge MCP"]
        MCP7["OCR MCP"]
    end

    subgraph "Data Layer 数据层"
        MYSQL[("MySQL 8<br/>业务数据<br/>sys_* 表")]
        REDIS[("Redis<br/>Session / Cache<br/>Rate Limit")]
        MILVUS[("Milvus<br/>向量数据库<br/>文档 Embedding")]
        MINIO[("MinIO<br/>对象存储<br/>文件 / 图片")]
    end

    subgraph "RAG Pipeline RAG 管线"
        UPLOAD["文件上传"]
        MINERU["MinerU OCR<br/>文档解析"]
        CHUNK["Chunk 分割"]
        EMBED["BGE-M3<br/>混合向量化"]
        RERANK["BGE-Reranker<br/>重排序"]
    end

    VUE -->|"RESTful API"| FASTAPI
    VUE -->|"SSE Stream"| SSE_CLIENT
    SSE_CLIENT -->|"Event Stream"| FASTAPI
    FASTAPI --> AUTH
    AUTH --> RBAC_MID
    RBAC_MID --> CORS
    CORS --> RATE_LIMIT
    RATE_LIMIT --> LANGGRAPH_MGR

    LANGGRAPH_MGR --> MAIN_GRAPH
    MAIN_GRAPH --> SUB1
    MAIN_GRAPH --> SUB2
    MAIN_GRAPH --> SUB3
    MAIN_GRAPH --> SUB4

    SUB1 --> MCP_GATEWAY
    SUB2 --> MCP_GATEWAY
    SUB3 --> MCP_GATEWAY
    SUB4 --> MCP_GATEWAY

    MCP_GATEWAY --> MCP1
    MCP_GATEWAY --> MCP2
    MCP_GATEWAY --> MCP3
    MCP_GATEWAY --> MCP4
    MCP_GATEWAY --> MCP5
    MCP_GATEWAY --> MCP6
    MCP_GATEWAY --> MCP7

    MCP1 --> MYSQL
    MCP1 --> REDIS
    MCP6 --> MILVUS
    MCP7 --> MINIO

    UPLOAD --> MINERU
    MINERU --> CHUNK
    CHUNK --> EMBED
    EMBED --> MILVUS
    MILVUS --> RERANK
    RERANK --> MCP6
```

### 2.2 架构层次职责

| 层次 | 名称 | 职责 | 禁止事项 |
|------|------|------|----------|
| L1 | Presentation Layer | Vue3 SPA，用户交互、SSE 流式消费 | 禁止直接访问数据库 |
| L2 | Gateway Layer | FastAPI 网关，认证鉴权、限流、路由转发 | 禁止包含业务逻辑 |
| L3 | AI Orchestration Layer | LangGraph 多图调度，意图路由、流式输出 | 禁止访问数据库/缓存 |
| L4 | Infrastructure Layer | MCP 工具网关，外部系统对接 | 禁止包含业务编排逻辑 |
| L5 | Data Layer | MySQL / Redis / Milvus / MinIO 数据存储 | 无 |

---

## 3. LangGraph 多图架构

### 3.1 Main Graph 设计

Main Graph 是系统的核心调度器，仅负责以下六项职责：

```mermaid
stateDiagram-v2
    [*] --> SessionCheck: 用户请求
    SessionCheck --> LoginCheck: Session 有效
    SessionCheck --> AuthFail: Session 无效
    LoginCheck --> IntentRouter: 已登录
    LoginCheck --> AuthFail: 未登录
    IntentRouter --> RequirementGraph: 意图=需求澄清
    IntentRouter --> SupplierGraph: 意图=供应商评估
    IntentRouter --> ContractGraph: 意图=三单匹配
    IntentRouter --> QAGraph: 意图=智能问答
    RequirementGraph --> StreamingOutput: 完成
    SupplierGraph --> StreamingOutput: 完成
    ContractGraph --> StreamingOutput: 完成
    QAGraph --> StreamingOutput: 完成
    StreamingOutput --> CheckpointSave: 流式输出
    CheckpointSave --> [*]
    AuthFail --> [*]: 返回错误
```

**Main Graph State 定义：**

```python
from typing import TypedDict, List, Optional, Annotated
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class MainGraphState(TypedDict):
    """Main Graph 全局 State"""
    # 会话
    session_id: str
    user_id: str
    tenant_id: str

    # 消息历史（自动累加）
    messages: Annotated[List[BaseMessage], add_messages]

    # 意图路由
    intent: str
    intent_confidence: float

    # 流式输出
    stream_buffer: List[str]

    # 错误
    error_code: str
    error_message: str
```

**Main Graph 6 大职责（严格限定）：**

| 序号 | 职责 | 说明 | 实现 |
|------|------|------|------|
| 1 | Session | 会话生命周期管理（创建/恢复/过期） | Redis 存储 |
| 2 | Login | 用户登录态校验（JWT Token 验证） | JWT Middleware |
| 3 | Intent Router | 基于用户输入进行意图分类，路由到对应 Sub Graph | LLM + Prompt |
| 4 | Streaming | 流式输出 Token，通过 SSE 推送到前端 | LangGraph streaming |
| 5 | Checkpoint | Graph 执行状态快照，支持断点续传 | LangGraph Checkpointer |
| 6 | Memory | 跨轮次对话记忆管理 | LangGraph Memory |

**Main Graph 禁止事项：**

- 禁止包含任何业务逻辑
- 禁止访问 MySQL / Milvus / MinIO
- 禁止直接调用 MCP Tool
- 禁止修改 Sub Graph 的 State

### 3.2 Sub Graph 设计

4 个业务 Sub Graph：

| Sub Graph | 文件名 | 业务场景 | MCP 依赖 |
|-----------|--------|----------|----------|
| RequirementGraph | requirement_graph.py | 采购需求澄清 | ERP MCP / Inventory MCP / Budget MCP |
| SupplierGraph | supplier_graph.py | 供应商综合评估 | SRM MCP / Supplier MCP |
| ContractGraph | contract_graph.py | 三单匹配（合同/订单/发票） | ERP MCP / OCR MCP |
| QAGraph | purchase_qa_graph.py | 采购智能问答 | Knowledge MCP |

**Sub Graph 通用 State 定义：**

```python
from typing import TypedDict, List, Optional, Dict, Any, Annotated
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class SubGraphBaseState(TypedDict):
    """Sub Graph 基础 State"""
    # 继承 Main Graph 上下文
    session_id: str
    user_id: str
    tenant_id: str
    messages: Annotated[List[BaseMessage], add_messages]

    # 业务数据
    business_context: Dict[str, Any]
    mcp_results: List[Dict[str, Any]]

    # 流式输出
    stream_buffer: List[str]

    # 重试
    retry_count: int
    max_retries: int

    # 错误
    error_code: str
    error_message: str
```

**Sub Graph 必须实现的节点：**

| 节点 | 职责 | 是否为必须 |
|------|------|-----------|
| context_prepare | 准备业务上下文，调用 MCP 获取数据 | 是 |
| reasoning | LLM 推理与决策 | 是 |
| tool_execute | 执行确定性 Tool（非 LLM 工具） | 否 |
| result_format | 结果格式化与汇总 | 是 |
| error_handler | 统一异常处理 | 是 |

---

## 4. MCP 工具调用体系

### 4.1 MCP 架构

```mermaid
sequenceDiagram
    participant SG as Sub Graph
    participant GW as MCP Gateway
    participant REG as MCP Registry
    participant ERP as ERP MCP
    participant SRM as SRM MCP
    participant INV as Inventory MCP
    participant BUD as Budget MCP
    participant SUP as Supplier MCP
    participant KNW as Knowledge MCP
    participant OCR as OCR MCP

    SG->>GW: tool_call(tool_name, params)
    GW->>REG: lookup(tool_name)
    REG-->>GW: MCP endpoint + schema
    GW->>ERP: call (if erp.*)
    GW->>SRM: call (if srm.*)
    GW->>INV: call (if inventory.*)
    GW->>BUD: call (if budget.*)
    GW->>SUP: call (if supplier.*)
    GW->>KNW: call (if knowledge.*)
    GW->>OCR: call (if ocr.*)
    ERP-->>GW: ToolResponse
    SRM-->>GW: ToolResponse
    INV-->>GW: ToolResponse
    BUD-->>GW: ToolResponse
    SUP-->>GW: ToolResponse
    KNW-->>GW: ToolResponse
    OCR-->>GW: ToolResponse
    GW-->>SG: unified ToolResponse
```

### 4.2 MCP 目录

| MCP 名称 | Tool 前缀 | 用途 | 依赖数据库 |
|----------|----------|------|-----------|
| ERP MCP | `erp.*` | 采购订单、合同、发票查询 | MySQL |
| SRM MCP | `srm.*` | 供应商关系管理 | MySQL |
| Inventory MCP | `inventory.*` | 库存查询 | MySQL |
| Budget MCP | `budget.*` | 预算查询与校验 | MySQL |
| Supplier MCP | `supplier.*` | 供应商评估与评分 | MySQL + Redis |
| Knowledge MCP | `knowledge.*` | 知识库检索（RAG） | Milvus |
| OCR MCP | `ocr.*` | 文档解析与结构化 | MinIO |

---

## 5. RAG 检索增强生成管线

```mermaid
flowchart LR
    A["文件上传<br/>(PDF/DOCX/IMG)"] --> B["MinIO<br/>原始文件存储"]
    B --> C["MinerU OCR<br/>文档解析为 Markdown"]
    C --> D["Chunk 分割<br/>(语义分块 512 tokens)"]
    D --> E["BGE-M3<br/>混合向量化<br/>(Dense + Sparse)"]
    E --> F["Milvus<br/>向量存储<br/>Collection: purchase_knowledge"]
    F --> G["Hybrid Search<br/>(Dense + Sparse)"]
    G --> H["BGE-Reranker-v2-M3<br/>精排 Top-K"]
    H --> I["Prompt 组装<br/>注入上下文"]
    I --> J["LLM 生成<br/>流式输出"]
```

**RAG Pipeline 关键参数（固定，不可修改）：**

| 参数 | 值 | 说明 |
|------|----|------|
| Chunk Size | 512 tokens | 语义分块长度 |
| Chunk Overlap | 64 tokens | 块间重叠 |
| Embedding Model | BGE-M3 | 混合向量模型 |
| Dense Dim | 1024 | 稠密向量维度 |
| Sparse Dim | 动态 | 稀疏向量维度 |
| Milvus Collection | `purchase_knowledge` | 向量集合名称 |
| Metric Type (Dense) | COSINE | 稠密向量相似度 |
| Metric Type (Sparse) | IP | 稀疏向量相似度 |
| Hybrid Weights | 0.5 / 0.5 | 混合检索权重 |
| Reranker Top-K | 10 | 精排前 K 条 |
| Final Top-K | 5 | 最终返回条数 |

---

## 6. 数据存储架构

### 6.1 存储分工

```mermaid
graph LR
    subgraph "业务数据"
        MYSQL["MySQL 8<br/>sys_user<br/>sys_role<br/>sys_permission<br/>purchase_order<br/>supplier_info<br/>contract_info<br/>invoice_info<br/>login_log<br/>system_config"]
    end

    subgraph "缓存与状态"
        REDIS["Redis<br/>Session Token<br/>Rate Limit Counter<br/>Graph Checkpoint<br/>API Cache"]
    end

    subgraph "向量存储"
        MILVUS["Milvus<br/>purchase_knowledge<br/>Dense Vector (1024)<br/>Sparse Vector"]
    end

    subgraph "对象存储"
        MINIO["MinIO<br/>原始文档 (PDF/IMG)<br/>MinerU 输出<br/>导出文件"]
    end
```

### 6.2 数据库选型理由

| 数据库 | 选型理由 |
|--------|----------|
| MySQL 8 | 业务数据强一致性要求，事务支持，ACID |
| Redis | 高性能缓存，Session 存储，Graph Checkpoint 持久化 |
| Milvus | 向量相似度检索，支持混合检索（Dense + Sparse），COSINE + IP 双度量 |
| MinIO | S3 兼容对象存储，本地化部署，文件/图片/文档存储 |

---

## 7. 前后端通信

### 7.1 RESTful API 规范

- 所有业务 API 使用 RESTful 风格
- 基础路径: `/api/v1/`
- 认证方式: JWT Bearer Token（Header: `Authorization: Bearer <token>`）
- 请求格式: `application/json`
- 响应格式: 统一 JSON 结构

### 7.2 SSE 流式协议

- 路径: `/api/v1/chat/stream`
- 认证方式: JWT Bearer Token
- Content-Type: `text/event-stream`
- 事件类型:

| Event | 说明 |
|-------|------|
| `token` | LLM 输出的单个 Token |
| `tool_call` | MCP Tool 调用开始 |
| `tool_result` | MCP Tool 调用结果 |
| `graph_node` | Graph Node 执行状态 |
| `error` | 错误信息 |
| `done` | 流式结束 |

---

## 8. 网络拓扑

```mermaid
graph TB
    subgraph "客户端"
        BROWSER["浏览器<br/>Vue3 SPA"]
    end

    subgraph "DMZ"
        NGINX["Nginx<br/>反向代理 + HTTPS"]
    end

    subgraph "应用层 Docker"
        FE["Frontend Container<br/>Vue3 + Nginx"]
        BE["Backend Container<br/>FastAPI + Uvicorn"]
        AI["AI Container<br/>LangGraph Manager"]
    end

    subgraph "数据层 Docker"
        MYSQL_DB["MySQL Container"]
        REDIS_DB["Redis Container"]
        MILVUS_DB["Milvus Container"]
        MINIO_DB["MinIO Container"]
    end

    BROWSER -->|"HTTPS :443"| NGINX
    NGINX -->|":80"| FE
    NGINX -->|"/api/*"| BE
    BE --> AI
    BE --> MYSQL_DB
    BE --> REDIS_DB
    AI --> MYSQL_DB
    AI --> REDIS_DB
    AI --> MILVUS_DB
    AI --> MINIO_DB
```

---

## 9. 异常处理体系

### 9.1 异常分层

| 层级 | 异常类型 | 处理方式 |
|------|----------|----------|
| Gateway | 认证失败、权限不足、参数校验失败 | 返回 HTTP 4xx |
| Graph | LLM 调用失败、Tool 调用超时 | 重试 → 降级 → 返回错误 |
| MCP | 外部系统不可用、超时 | 重试 3 次 → 熔断 → 返回降级结果 |
| Data | 数据库连接失败、查询超时 | 连接池重连 → 返回 HTTP 500 |

### 9.2 全局错误码体系

| 错误码范围 | 说明 |
|-----------|------|
| 0 | 成功 |
| 1000-1999 | 认证鉴权错误 |
| 2000-2999 | 参数校验错误 |
| 3000-3999 | 业务逻辑错误 |
| 4000-4999 | Graph 执行错误 |
| 5000-5999 | MCP 调用错误 |
| 6000-6999 | RAG 管线错误 |
| 9000-9999 | 系统内部错误 |

---

## 10. 性能要求

| 指标 | 目标值 | 测量方式 |
|------|--------|----------|
| API 响应时间 (P95) | < 500ms | FastAPI middleware |
| SSE 首 Token 延迟 | < 2s | Graph 内部计时 |
| RAG 检索延迟 | < 500ms | Milvus 查询耗时 |
| MCP Tool 调用超时 | 30s | Gateway 超时配置 |
| 并发用户数 | 100 | 压力测试 |
| Milvus 集合容量 | 100 万条 | 监控告警 |

---

## 11. 安全要求

| 安全项 | 实现方式 |
|--------|----------|
| 传输安全 | HTTPS (TLS 1.2+) |
| 认证 | JWT (Access Token 2h + Refresh Token 7d) |
| 鉴权 | RBAC (角色-权限-资源) |
| 密码存储 | bcrypt 哈希 |
| SQL 注入防护 | SQLAlchemy 参数化查询 |
| XSS 防护 | Vue3 默认转义 + CSP Header |
| CSRF 防护 | SameSite Cookie + CSRF Token |
| API 限流 | Redis 滑动窗口，100 req/min per user |
| 文件上传 | 白名单扩展名 + 大小限制 50MB |

---

## 12. AI Coding Constraints（代码生成约束）

```
1. 严格遵循四层架构，不得跨层调用。
2. Repository 层是唯一允许数据库操作的层。
3. Service 层禁止直接写 SQL。
4. Graph 层禁止访问数据库、禁止包含 SQL。
5. API 层禁止访问数据库、禁止包含业务逻辑。
6. 所有 MCP Tool 调用必须通过 MCP Gateway。
7. 所有配置读取统一通过 settings.py。
8. 所有 Prompt 存储在 prompt/ 目录，禁止写死在 Python 中。
9. 所有日志使用 Loguru，禁止使用 print 或 logging。
10. 所有异常使用全局异常体系。
11. 所有 Python 代码必须包含完整类型注解。
12. 所有 Pydantic 模型使用 v2 语法。
13. 所有 SQLAlchemy 使用 2.x 风格（DeclarativeBase）。
14. 所有 Graph 必须实现 Streaming + Checkpoint + Retry + Memory。
15. 前端所有 API 调用通过 Axios 实例，统一拦截器。
```

---

## 13. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整系统架构定义 |
