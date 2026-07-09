# 01 MCP 平台架构文档

> **文档版本:** v1.0
>
> **所属阶段:** Phase 04 — MCP Platform
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 02 全部文档 / Phase 03 全部文档
>
> **后续文档:** 02_ERP_MCP.md / 03_SRM_MCP.md / 04_INVENTORY_MCP.md / 05_BUDGET_MCP.md / 06_SUPPLIER_MCP.md / 07_KNOWLEDGE_MCP.md / 08_OCR_MCP.md
>
> **冻结原则:** 本文档定义的 MCP 架构、Gateway 接口、通用 Schema、调用协议为最终版本，后续阶段不得修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改 MCP Gateway 架构设计。
严禁修改 Tool 命名规范（module.action 格式）。
严禁修改 MCP 调用协议（统一 Request/Response Schema）。
严禁新增 MCP Server（固定 7 个：ERP / SRM / Inventory / Budget / Supplier / Knowledge / OCR）。
严禁删除 MCP Server。
严禁修改 MCP Tool 的 input_schema / output_schema 定义。
严禁在 Graph 层绕过 MCP Gateway 直接调用 Tool。
严禁在 MCP 层包含业务编排逻辑（只负责数据读写）。
严禁将 MCP Tool 的超时/重试策略写死在代码中（必须通过配置）。
严禁在 MCP Tool 中硬编码 Prompt。
```

---

## 1. 文档目标

定义 Purchase AI Agent Platform 的 MCP（Model Context Protocol）平台完整架构，包括：

- MCP Gateway 统一调用网关设计
- 7 个 MCP Server 的职责划分与 Tool 清单
- 统一的 Tool Schema 规范（Input / Output / Request / Response）
- MCP 调用生命周期（注册 → 路由 → 调用 → 返回）
- 重试策略、超时策略、缓存策略、熔断策略
- MCP 权限模型与鉴权机制
- 全局日志与监控体系
- 统一的异常处理与错误码体系
- 所有 MCP Tool 的通用基类设计

AI 依据本文档可生成完整的 MCP Gateway 及所有 MCP Server 的基础框架代码。

---

## 2. MCP 平台架构总览

### 2.1 架构定位

MCP 平台是四层架构中的基础设施层（Infrastructure Layer），位于 AI 编排层与数据层之间：

```
LangGraph Main Graph / Sub Graph
        |
        | tool_call(tool_name, params)
        v
   MCP Gateway（统一入口）
        |
        | 路由 + 鉴权 + 限流 + 缓存
        v
   ┌─────┬──────┬───────────┬────────┬──────────┬──────────┬─────┐
   │ ERP │ SRM  │ Inventory │ Budget │ Supplier │ Knowledge │ OCR │
   │ MCP │ MCP  │   MCP     │  MCP   │   MCP    │   MCP     │ MCP │
   └──┬──┴──┬───┴─────┬─────┴───┬────┴────┬─────┴────┬─────┴──┬──┘
      |     |         |         |         |          |        |
   MySQL  MySQL    MySQL    MySQL   MySQL+Redis  Milvus   MinIO
```

### 2.2 架构分层

| 层次 | 组件 | 职责 | 禁止事项 |
|------|------|------|----------|
| 调用层 | LangGraph Sub Graph | 编排 MCP 调用序列，组装业务上下文 | 禁止直接调用 MCP Tool |
| 网关层 | MCP Gateway | 统一路由、鉴权、限流、缓存、熔断 | 禁止包含业务逻辑 |
| 执行层 | 7 个 MCP Server | 对外部系统/数据库的封装操作 | 禁止包含业务编排逻辑 |
| 数据层 | MySQL / Redis / Milvus / MinIO | 底层数据存储 | 无 |

### 2.3 系统架构 Mermaid

```mermaid
graph TB
    subgraph "Caller Layer 调用层"
        SG1["Requirement Graph<br/>采购需求澄清"]
        SG2["Supplier Graph<br/>供应商评估"]
        SG3["Contract Graph<br/>三单匹配"]
        SG4["QA Graph<br/>智能问答"]
    end

    subgraph "MCP Gateway 网关层"
        GW_ROUTER["Tool Router<br/>tool_name → MCP Server"]
        GW_AUTH["Auth Filter<br/>用户权限校验"]
        GW_RATELIMIT["Rate Limiter<br/>Token Bucket"]
        GW_CACHE["Cache Manager<br/>Redis 缓存"]
        GW_CIRCUIT["Circuit Breaker<br/>熔断器"]
        GW_LOG["Log Collector<br/>调用日志"]
    end

    subgraph "MCP Server Layer 执行层"
        ERP["ERP MCP<br/>erp.*"]
        SRM["SRM MCP<br/>srm.*"]
        INV["Inventory MCP<br/>inventory.*"]
        BUD["Budget MCP<br/>budget.*"]
        SUP["Supplier MCP<br/>supplier.*"]
        KNW["Knowledge MCP<br/>knowledge.*"]
        OCR["OCR MCP<br/>ocr.*"]
    end

    subgraph "Data Layer 数据层"
        MYSQL[("MySQL 8<br/>业务数据")]
        REDIS[("Redis<br/>缓存/状态")]
        MILVUS[("Milvus<br/>向量检索")]
        MINIO[("MinIO<br/>对象存储")]
    end

    SG1 --> GW_ROUTER
    SG2 --> GW_ROUTER
    SG3 --> GW_ROUTER
    SG4 --> GW_ROUTER

    GW_ROUTER --> GW_AUTH
    GW_AUTH --> GW_RATELIMIT
    GW_RATELIMIT --> GW_CACHE
    GW_CACHE --> GW_CIRCUIT
    GW_CIRCUIT --> GW_LOG

    GW_LOG --> ERP
    GW_LOG --> SRM
    GW_LOG --> INV
    GW_LOG --> BUD
    GW_LOG --> SUP
    GW_LOG --> KNW
    GW_LOG --> OCR

    ERP --> MYSQL
    SRM --> MYSQL
    INV --> MYSQL
    BUD --> MYSQL
    SUP --> MYSQL
    SUP --> REDIS
    KNW --> MILVUS
    OCR --> MINIO
```

---

## 3. MCP Gateway 设计

### 3.1 Gateway 职责

MCP Gateway 是 Sub Graph 与 MCP Tool 之间的唯一调用入口，负责：

| 职责 | 说明 | 实现方式 |
|------|------|----------|
| Tool 注册 | 启动时扫描并注册所有 MCP Tool | 装饰器自动注册 |
| 路由分发 | 根据 `tool_name` 路由到正确的 MCP Server | 前缀匹配 `module.*` |
| 权限校验 | 验证调用者是否有权调用该 Tool | RBAC + Tool 白名单 |
| 限流控制 | 防止过量调用导致下游系统过载 | Token Bucket（Redis） |
| 缓存管理 | 查询类 Tool 的 Redis 缓存 | TTL + Cache-Aside |
| 熔断保护 | 下游系统异常时自动熔断 | Circuit Breaker Pattern |
| 日志收集 | 记录每次 Tool 调用的完整信息 | Loguru 结构化日志 |
| 结果统一 | 将各 MCP 返回统一为标准 Response | Unified Response Schema |
| 重试管理 | 可重试异常自动重试 | Exponential Backoff |

### 3.2 Gateway 核心接口

```python
# backend/mcp/gateway.py

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from loguru import logger


class ToolCallStatus(str, Enum):
    """Tool 调用状态"""
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CIRCUIT_OPEN = "circuit_open"
    RATE_LIMITED = "rate_limited"
    PERMISSION_DENIED = "permission_denied"
    CACHE_HIT = "cache_hit"


@dataclass
class MCPToolCall:
    """MCP Tool 调用请求"""
    server_name: str
    """MCP Server 名称: erp / srm / inventory / budget / supplier / knowledge / ocr"""

    tool_name: str
    """Tool 名称: erp.query_purchase_order"""

    params: Dict[str, Any]
    """调用参数"""

    caller_user_id: str = ""
    """调用者用户 ID"""

    caller_session_id: str = ""
    """调用者 Session ID"""

    trace_id: str = ""
    """链路追踪 ID"""

    skip_cache: bool = False
    """是否跳过缓存"""


@dataclass
class MCPToolResponse:
    """MCP Tool 调用响应"""
    server_name: str
    """MCP Server 名称"""

    tool_name: str
    """Tool 名称"""

    success: bool
    """是否成功"""

    status: ToolCallStatus
    """调用状态"""

    data: Optional[Dict[str, Any]] = None
    """返回数据"""

    error: Optional[str] = None
    """错误信息（失败时）"""

    error_code: Optional[str] = None
    """错误码（失败时）"""

    elapsed_ms: float = 0.0
    """耗时（毫秒）"""

    retry_count: int = 0
    """重试次数"""

    from_cache: bool = False
    """是否来自缓存"""

    timestamp: datetime = field(default_factory=datetime.now)
    """响应时间戳"""


class MCPGateway:
    """MCP Gateway — 统一调用入口

    单例模式，全局唯一。
    负责 Tool 注册、路由、鉴权、限流、缓存、熔断。
    """

    _instance: Optional["MCPGateway"] = None

    # Tool 注册表: {tool_name: MCPTool}
    _registry: Dict[str, "BaseMCPTool"]

    # 熔断器状态: {server_name: CircuitBreakerState}
    _circuit_breakers: Dict[str, Dict[str, Any]]

    # 限流计数器: {tool_name: TokenBucket}
    _rate_limiters: Dict[str, Any]

    # Redis 缓存客户端
    _cache_client: Any

    def __new__(cls) -> "MCPGateway":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._registry = {}
            cls._instance._circuit_breakers = {}
            cls._instance._rate_limiters = {}
        return cls._instance

    def register(self, tool: "BaseMCPTool") -> None:
        """注册 MCP Tool"""
        self._registry[tool.full_name] = tool
        logger.info(f"MCP Tool 注册: {tool.full_name}")

    def get_tool(self, tool_name: str) -> Optional["BaseMCPTool"]:
        """获取已注册的 MCP Tool"""
        return self._registry.get(tool_name)

    def list_tools(self) -> List[Dict[str, Any]]:
        """列出所有已注册 Tool"""
        return [
            {
                "name": tool.full_name,
                "description": tool.description,
                "input_schema": tool.input_schema,
                "timeout": tool.timeout,
                "max_retries": tool.max_retries,
                "cache_ttl": tool.cache_ttl,
                "required_permissions": tool.required_permissions,
            }
            for tool in self._registry.values()
        ]

    async def call(self, call: MCPToolCall) -> MCPToolResponse:
        """调用 MCP Tool（完整生命周期）"""
        # 1. 查找 Tool
        # 2. 鉴权校验
        # 3. 限流检查
        # 4. 缓存查询
        # 5. 熔断检查
        # 6. 执行 Tool
        # 7. 记录日志
        # 8. 返回结果
        pass

    async def batch_call(
        self, calls: List[MCPToolCall]
    ) -> List[MCPToolResponse]:
        """并行批量调用 MCP Tool"""
        pass
```

### 3.3 Gateway 调用流程

```mermaid
sequenceDiagram
    participant SG as Sub Graph
    participant GW as MCP Gateway
    participant REG as Tool Registry
    participant AUTH as Auth Filter
    participant RL as Rate Limiter
    participant CACHE as Cache Manager
    participant CB as Circuit Breaker
    participant MCP as MCP Server
    participant LOG as Log Collector

    SG->>GW: call(MCPToolCall)
    GW->>REG: lookup(tool_name)
    alt Tool 未注册
        REG-->>GW: Tool Not Found
        GW-->>SG: Error: TOOL_NOT_FOUND
    end
    REG-->>GW: MCPTool Instance

    GW->>AUTH: check_permission(user_id, tool_name)
    alt 权限不足
        AUTH-->>GW: Permission Denied
        GW-->>SG: Error: PERMISSION_DENIED
    end
    AUTH-->>GW: OK

    GW->>RL: check_rate_limit(tool_name, user_id)
    alt 超过限流
        RL-->>GW: Rate Limited
        GW-->>SG: Error: RATE_LIMITED
    end
    RL-->>GW: OK

    opt 启用缓存 & 非 skip_cache
        GW->>CACHE: get(cache_key)
        alt 缓存命中
            CACHE-->>GW: Cached Data
            GW->>LOG: log(cache_hit)
            GW-->>SG: Success (from cache)
        end
    end

    GW->>CB: check_circuit(server_name)
    alt 熔断器打开
        CB-->>GW: Circuit Open
        GW->>LOG: log(circuit_open)
        GW-->>SG: Error: CIRCUIT_OPEN
    end
    CB-->>GW: OK

    GW->>MCP: execute(params)
    alt 执行成功
        MCP-->>GW: ToolResponse
        GW->>CACHE: set(cache_key, data, ttl)
        GW->>CB: report_success()
        GW->>LOG: log(success)
        GW-->>SG: Success
    else 超时
        MCP--xGW: Timeout
        alt retry_count < max_retries
            GW->>MCP: retry execute(params)
        else 超过最大重试
            GW->>CB: report_failure()
            GW->>LOG: log(timeout)
            GW-->>SG: Error: TIMEOUT
        end
    else 执行失败
        MCP--xGW: Exception
        GW->>CB: report_failure()
        GW->>LOG: log(error)
        GW-->>SG: Error: FAILED
    end
```

### 3.4 Tool 注册机制

所有 MCP Tool 使用装饰器自动注册到 Gateway：

```python
# backend/mcp/base.py

from functools import wraps
from typing import Dict, Any, Optional


class BaseMCPTool:
    """MCP Tool 基类"""

    # Tool 元信息
    server_name: str = ""
    """MCP Server 名称: erp / srm / inventory / budget / supplier / knowledge / ocr"""

    tool_name: str = ""
    """Tool 名称（不含前缀）: query_purchase_order"""

    @property
    def full_name(self) -> str:
        """完整名称: erp.query_purchase_order"""
        return f"{self.server_name}.{self.tool_name}"

    description: str = ""
    """Tool 描述"""

    input_schema: Dict[str, Any] = {}
    """输入参数 JSON Schema"""

    output_schema: Dict[str, Any] = {}
    """输出结果 JSON Schema"""

    # 运行时参数
    timeout: int = 30
    """超时时间（秒）"""

    max_retries: int = 3
    """最大重试次数"""

    retry_backoff_base: float = 1.0
    """重试退避基数（秒）"""

    retry_backoff_multiplier: float = 2.0
    """重试退避倍增因子"""

    cache_ttl: int = 0
    """缓存 TTL（秒），0 表示不缓存"""

    required_permissions: list[str] = []
    """所需权限列表: ["purchase:read", "supplier:read"]"""

    rate_limit: int = 0
    """每秒最大调用次数（0 表示不限流）"""

    def __init__(self):
        pass

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """执行 Tool 逻辑（子类必须实现）"""
        raise NotImplementedError("Subclass must implement execute()")

    async def validate_params(self, params: Dict[str, Any]) -> None:
        """参数校验"""
        # 根据 input_schema 进行 JSON Schema 校验
        pass


def register_mcp_tool(cls):
    """MCP Tool 注册装饰器

    用法:
        @register_mcp_tool
        class QueryPurchaseOrderTool(BaseMCPTool):
            server_name = "erp"
            tool_name = "query_purchase_order"
            ...
    """
    # 实例化并注册到 Gateway
    instance = cls()
    from backend.mcp.gateway import MCPGateway
    gateway = MCPGateway()
    gateway.register(instance)
    return cls
```

---

## 4. 7 个 MCP Server 概览

### 4.1 Server 清单

| 序号 | MCP Server | Tool 前缀 | 核心职责 | 数据源 | 文档 |
|------|-----------|----------|---------|--------|------|
| 1 | ERP MCP | `erp.*` | 采购订单、合同、发票查询与统计 | MySQL | 02_ERP_MCP.md |
| 2 | SRM MCP | `srm.*` | 供应商准入、绩效、分类、关系管理 | MySQL | 03_SRM_MCP.md |
| 3 | Inventory MCP | `inventory.*` | 库存查询、预警、出入库记录 | MySQL | 04_INVENTORY_MCP.md |
| 4 | Budget MCP | `budget.*` | 预算查询、校验、使用追踪 | MySQL | 05_BUDGET_MCP.md |
| 5 | Supplier MCP | `supplier.*` | 供应商综合评估、评分、风险分析 | MySQL + Redis | 06_SUPPLIER_MCP.md |
| 6 | Knowledge MCP | `knowledge.*` | 知识库语义检索、混合检索、FAQ | Milvus | 07_KNOWLEDGE_MCP.md |
| 7 | OCR MCP | `ocr.*` | 文档解析、发票识别、合同抽取 | MinIO | 08_OCR_MCP.md |

### 4.2 Server 与 Graph 的调用关系

| Sub Graph | 调用的 MCP Server |
|-----------|------------------|
| RequirementGraph | ERP / Inventory / Budget |
| SupplierGraph | SRM / Supplier |
| ContractGraph | ERP / OCR |
| QAGraph | Knowledge |

### 4.3 完整 Tool 清单

| 序号 | Tool 全名 | 所属 Server | 功能 | 缓存 | 权限 |
|------|----------|------------|------|------|------|
| 1 | `erp.query_purchase_order` | ERP | 按订单号查询采购订单 | 60s | `purchase:read` |
| 2 | `erp.query_purchase_history` | ERP | 查询历史采购记录（关键词/时间范围） | 60s | `purchase:read` |
| 3 | `erp.query_contract` | ERP | 按合同号查询合同详情 | 60s | `contract:read` |
| 4 | `erp.query_invoice` | ERP | 按发票号查询发票详情 | 60s | `invoice:read` |
| 5 | `erp.get_order_statistics` | ERP | 采购订单统计（按月/按品类） | 300s | `purchase:read` |
| 6 | `srm.get_supplier_profile` | SRM | 获取供应商档案（基本信息） | 300s | `supplier:read` |
| 7 | `srm.query_supplier_by_category` | SRM | 按品类查询供应商列表 | 120s | `supplier:read` |
| 8 | `srm.get_supplier_performance` | SRM | 查询供应商绩效评分 | 300s | `supplier:read` |
| 9 | `srm.get_supplier_certifications` | SRM | 查询供应商资质/认证 | 600s | `supplier:read` |
| 10 | `inventory.query_stock` | Inventory | 查询库存信息（关键词/物料编码） | 30s | `inventory:read` |
| 11 | `inventory.get_stock_alert` | Inventory | 获取库存预警信息 | 60s | `inventory:read` |
| 12 | `inventory.query_stock_history` | Inventory | 查询出入库历史记录 | 60s | `inventory:read` |
| 13 | `inventory.get_warehouse_list` | Inventory | 获取仓库列表 | 600s | `inventory:read` |
| 14 | `budget.check_budget` | Budget | 校验预算是否充足 | 30s | `budget:read` |
| 15 | `budget.query_budget_detail` | Budget | 查询预算详情（部门/年度） | 120s | `budget:read` |
| 16 | `budget.get_budget_usage` | Budget | 查询预算使用记录 | 60s | `budget:read` |
| 17 | `budget.get_budget_summary` | Budget | 获取年度预算汇总 | 300s | `budget:read` |
| 18 | `supplier.evaluate_supplier` | Supplier | 供应商综合评估（多维度评分） | 600s | `supplier:read` |
| 19 | `supplier.rank_suppliers` | Supplier | 供应商排名（按品类/指标） | 600s | `supplier:read` |
| 20 | `supplier.get_supplier_risk` | Supplier | 供应商风险评估 | 300s | `supplier:read` |
| 21 | `supplier.compare_suppliers` | Supplier | 供应商横向对比分析 | 300s | `supplier:read` |
| 22 | `knowledge.semantic_search` | Knowledge | 知识库语义检索（Dense + Sparse） | 120s | `knowledge:read` |
| 23 | `knowledge.faq_match` | Knowledge | FAQ 精确匹配 | 30s | `knowledge:read` |
| 24 | `knowledge.get_document_context` | Knowledge | 获取文档完整上下文 | 60s | `knowledge:read` |
| 25 | `ocr.parse_document` | OCR | 文档解析（PDF/图片 → Markdown） | 0 | `document:write` |
| 26 | `ocr.extract_invoice` | OCR | 发票信息提取（结构化） | 0 | `invoice:read` |
| 27 | `ocr.extract_contract` | OCR | 合同关键条款提取 | 0 | `contract:read` |
| 28 | `ocr.parse_table` | OCR | 表格识别与结构化 | 0 | `document:write` |

---

## 5. 统一 Request / Response 协议

### 5.1 调用请求（Tool Call Request）

```json
{
    "server_name": "erp",
    "tool_name": "query_purchase_order",
    "params": {
        "order_no": "PO-2026-00123",
        "include_details": true
    },
    "caller_user_id": "user_10001",
    "caller_session_id": "sess_abc123",
    "trace_id": "trace_xyz789",
    "skip_cache": false
}
```

**字段说明：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `server_name` | string | 是 | MCP Server 名称（erp/srm/inventory/budget/supplier/knowledge/ocr） |
| `tool_name` | string | 是 | Tool 名称（不含 server 前缀） |
| `params` | object | 是 | Tool 调用参数，必须符合 Tool 的 `input_schema` |
| `caller_user_id` | string | 是 | 调用者用户 ID（用于鉴权和审计） |
| `caller_session_id` | string | 是 | 调用者 Session ID（用于链路追踪） |
| `trace_id` | string | 是 | 全局链路追踪 ID（贯穿整个请求） |
| `skip_cache` | boolean | 否 | 是否跳过缓存，默认 `false` |

### 5.2 调用响应（Tool Call Response）

**成功响应：**

```json
{
    "server_name": "erp",
    "tool_name": "query_purchase_order",
    "success": true,
    "status": "success",
    "data": {
        "order_no": "PO-2026-00123",
        "supplier_name": "北京联想科技有限公司",
        "total_amount": 425000.00,
        "currency": "CNY",
        "items": [
            {
                "item_name": "ThinkPad X1 Carbon",
                "spec": "i7-1365U/32GB/1TB",
                "quantity": 50,
                "unit_price": 8500.00
            }
        ]
    },
    "elapsed_ms": 125.5,
    "retry_count": 0,
    "from_cache": false,
    "timestamp": "2026-07-09T12:00:00.000Z"
}
```

**失败响应：**

```json
{
    "server_name": "erp",
    "tool_name": "query_purchase_order",
    "success": false,
    "status": "failed",
    "error": "订单号 PO-2026-99999 不存在",
    "error_code": "MCP_ERP_0002",
    "elapsed_ms": 45.2,
    "retry_count": 0,
    "from_cache": false,
    "timestamp": "2026-07-09T12:00:01.000Z"
}
```

**超时响应：**

```json
{
    "server_name": "erp",
    "tool_name": "query_purchase_history",
    "success": false,
    "status": "timeout",
    "error": "Tool 调用超时（30s）",
    "error_code": "MCP_TIMEOUT",
    "elapsed_ms": 30000.0,
    "retry_count": 3,
    "from_cache": false,
    "timestamp": "2026-07-09T12:00:30.000Z"
}
```

### 5.3 响应状态枚举

| 状态 | 说明 | 触发条件 |
|------|------|----------|
| `success` | 调用成功 | Tool 正常执行并返回结果 |
| `failed` | 调用失败 | Tool 执行抛出异常 |
| `timeout` | 调用超时 | 执行时间超过 Tool 的 timeout |
| `circuit_open` | 熔断器打开 | 该 MCP Server 连续失败次数超过阈值 |
| `rate_limited` | 触发限流 | 调用频率超过 Tool 的 rate_limit |
| `permission_denied` | 权限不足 | 用户缺少 Tool 所需的权限 |
| `cache_hit` | 缓存命中 | 从 Redis 缓存返回结果 |

---

## 6. 重试策略

### 6.1 重试规则

所有 MCP Tool 调用失败时自动重试，遵循以下规则：

| 规则 | 值 | 说明 |
|------|----|------|
| 最大重试次数 | 3 | 默认值，可通过 `max_retries` 覆盖 |
| 退避策略 | Exponential Backoff | 指数退避 |
| 退避基数 | 1.0s | 首次重试等待 1 秒 |
| 退避倍增因子 | 2.0 | 第 n 次重试等待 `base * multiplier^n` 秒 |
| 最大退避间隔 | 10s | 单次重试最大等待时间 |
| 可重试异常 | TimeoutError / ConnectionError / HTTP 5xx | 仅这些异常触发重试 |
| 不可重试异常 | ValueError / PermissionError / HTTP 4xx | 直接返回失败 |

### 6.2 重试时序

```mermaid
sequenceDiagram
    participant GW as MCP Gateway
    participant MCP as MCP Server

    Note over GW: 第 0 次调用

    GW->>MCP: execute(params)
    MCP--xGW: TimeoutError (30s)

    Note over GW: 第 1 次重试 (等待 1.0s)
    GW->>MCP: retry execute(params)
    MCP--xGW: TimeoutError (30s)

    Note over GW: 第 2 次重试 (等待 2.0s)
    GW->>MCP: retry execute(params)
    MCP--xGW: TimeoutError (30s)

    Note over GW: 第 3 次重试 (等待 4.0s)
    GW->>MCP: retry execute(params)
    MCP-->>GW: Success

    Note over GW: 返回结果 (总耗时 ~97s)
```

### 6.3 重试实现

```python
# backend/mcp/retry.py

import asyncio
from typing import TypeVar, Callable, Awaitable
from loguru import logger


T = TypeVar("T")

RETRYABLE_EXCEPTIONS = (
    TimeoutError,
    ConnectionError,
    ConnectionRefusedError,
    OSError,
)


async def retry_with_backoff(
    fn: Callable[..., Awaitable[T]],
    *args,
    max_retries: int = 3,
    backoff_base: float = 1.0,
    backoff_multiplier: float = 2.0,
    max_backoff: float = 10.0,
    **kwargs,
) -> T:
    """指数退避重试

    Args:
        fn: 异步函数
        max_retries: 最大重试次数
        backoff_base: 退避基数（秒）
        backoff_multiplier: 退避倍增因子
        max_backoff: 最大退避间隔（秒）

    Returns:
        函数执行结果

    Raises:
        最后一次执行的异常
    """
    last_exception = None

    for attempt in range(max_retries + 1):
        try:
            result = await fn(*args, **kwargs)
            if attempt > 0:
                logger.info(f"重试成功 attempt={attempt}/{max_retries}")
            return result
        except RETRYABLE_EXCEPTIONS as e:
            last_exception = e
            if attempt < max_retries:
                delay = min(
                    backoff_base * (backoff_multiplier ** attempt),
                    max_backoff,
                )
                logger.warning(
                    f"调用失败，准备重试 attempt={attempt}/{max_retries} "
                    f"delay={delay:.1f}s error={e}"
                )
                await asyncio.sleep(delay)
            else:
                logger.error(
                    f"重试全部失败 max_retries={max_retries} error={e}"
                )
                raise

    raise last_exception
```

---

## 7. 超时策略

### 7.1 超时配置

| 层级 | 超时时间 | 说明 |
|------|---------|------|
| Tool 默认超时 | 30s | 所有 Tool 的统一默认值 |
| 查询类 Tool 超时 | 15s | 简单数据库查询 |
| 计算类 Tool 超时 | 60s | 评估/排名/分析 |
| OCR 类 Tool 超时 | 120s | 文档解析耗时较长 |
| Gateway 总超时 | 180s | 包含所有重试的总时间上限 |

### 7.2 各 Tool 超时配置

| Tool | 超时时间 | 说明 |
|------|---------|------|
| `erp.query_purchase_order` | 15s | 单条查询 |
| `erp.query_purchase_history` | 30s | 可能涉及多表关联 |
| `erp.query_contract` | 15s | 单条查询 |
| `erp.query_invoice` | 15s | 单条查询 |
| `erp.get_order_statistics` | 60s | 聚合统计 |
| `srm.get_supplier_profile` | 15s | 单条查询 |
| `srm.query_supplier_by_category` | 30s | 列表查询 |
| `srm.get_supplier_performance` | 30s | 评分计算 |
| `srm.get_supplier_certifications` | 15s | 关联查询 |
| `inventory.query_stock` | 15s | 单条/批量查询 |
| `inventory.get_stock_alert` | 15s | 预警查询 |
| `inventory.query_stock_history` | 30s | 历史记录 |
| `inventory.get_warehouse_list` | 15s | 基础数据 |
| `budget.check_budget` | 15s | 单条查询 |
| `budget.query_budget_detail` | 15s | 单条查询 |
| `budget.get_budget_usage` | 30s | 使用记录 |
| `budget.get_budget_summary` | 30s | 汇总统计 |
| `supplier.evaluate_supplier` | 60s | 多维度计算 |
| `supplier.rank_suppliers` | 60s | 排名计算 |
| `supplier.get_supplier_risk` | 30s | 风险评估 |
| `supplier.compare_suppliers` | 60s | 对比分析 |
| `knowledge.semantic_search` | 30s | 向量检索 |
| `knowledge.faq_match` | 15s | 精确匹配 |
| `knowledge.get_document_context` | 15s | 文档查询 |
| `ocr.parse_document` | 120s | 大文件 OCR |
| `ocr.extract_invoice` | 60s | 发票 OCR |
| `ocr.extract_contract` | 60s | 合同 OCR |
| `ocr.parse_table` | 60s | 表格 OCR |

---

## 8. 缓存策略

### 8.1 缓存架构

```
Sub Graph → MCP Gateway
                |
                | 1. 计算 cache_key = f"{server_name}:{tool_name}:{params_hash}"
                v
            Redis Cache
                |
        ┌───────┴───────┐
        | Cache Hit     | Cache Miss
        v               v
    Return          Execute Tool
    Cached              |
    Result              v
                   Set Cache
                   (key, result, ttl)
```

### 8.2 缓存规则

| 规则 | 说明 |
|------|------|
| 缓存介质 | Redis |
| Key 格式 | `mcp_cache:{server_name}:{tool_name}:{md5(params_json)}` |
| TTL 配置 | 每个 Tool 独立配置（见 4.3 节 Tool 清单中的缓存列） |
| 写策略 | Cache-Aside（先查缓存，未命中则执行并回写） |
| 缓存穿透 | 空结果也缓存（TTL 30s），防止缓存击穿 |
| 缓存雪崩 | TTL 增加随机偏移（±10%），避免集中过期 |
| 跳过缓存 | 调用方通过 `skip_cache=true` 强制跳过 |
| 缓存预热 | 系统启动时预热高频 Tool 的缓存 |
| 缓存失效 | 数据更新类 Tool 执行后，清除关联缓存 |

### 8.3 缓存实现

```python
# backend/mcp/cache.py

import json
import hashlib
from typing import Dict, Any, Optional
from loguru import logger


class MCPCacheManager:
    """MCP 缓存管理器"""

    CACHE_PREFIX = "mcp_cache"

    def __init__(self, redis_client):
        self.redis = redis_client

    def _build_cache_key(
        self, server_name: str, tool_name: str, params: Dict[str, Any]
    ) -> str:
        """构建缓存 Key"""
        params_json = json.dumps(params, sort_keys=True, ensure_ascii=False)
        params_hash = hashlib.md5(params_json.encode()).hexdigest()[:16]
        return f"{self.CACHE_PREFIX}:{server_name}:{tool_name}:{params_hash}"

    async def get(
        self, server_name: str, tool_name: str, params: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """从缓存获取"""
        key = self._build_cache_key(server_name, tool_name, params)
        cached = await self.redis.get(key)
        if cached:
            logger.debug(f"缓存命中: {key}")
            return json.loads(cached)
        return None

    async def set(
        self,
        server_name: str,
        tool_name: str,
        params: Dict[str, Any],
        data: Dict[str, Any],
        ttl: int,
    ) -> None:
        """写入缓存"""
        if ttl <= 0:
            return
        key = self._build_cache_key(server_name, tool_name, params)
        # TTL 增加随机偏移（±10%）防止缓存雪崩
        import random
        jitter = int(ttl * 0.1 * (random.random() * 2 - 1))
        effective_ttl = max(1, ttl + jitter)
        await self.redis.setex(key, effective_ttl, json.dumps(data, ensure_ascii=False))
        logger.debug(f"缓存写入: {key} ttl={effective_ttl}s")

    async def invalidate(self, server_name: str, tool_name: str) -> None:
        """使指定 Tool 的所有缓存失效"""
        pattern = f"{self.CACHE_PREFIX}:{server_name}:{tool_name}:*"
        # 使用 SCAN 避免 KEYS 阻塞
        cursor = 0
        deleted = 0
        while True:
            cursor, keys = await self.redis.scan(cursor, match=pattern, count=100)
            if keys:
                await self.redis.delete(*keys)
                deleted += len(keys)
            if cursor == 0:
                break
        logger.info(f"缓存失效: {pattern} deleted={deleted}")
```

---

## 9. 熔断策略

### 9.1 熔断器设计

当某个 MCP Server 持续失败时，自动熔断以保护系统：

| 参数 | 值 | 说明 |
|------|----|------|
| 失败阈值 | 5 | 连续失败 5 次触发熔断 |
| 熔断时长 | 60s | 熔断持续 60 秒 |
| 半开探测 | 1 次 | 熔断后允许 1 次探测请求 |
| 滑动窗口 | 60s | 统计最近 60 秒的失败率 |
| 失败率阈值 | 50% | 窗口内失败率超过 50% 触发熔断 |

### 9.2 熔断状态机

```mermaid
stateDiagram-v2
    [*] --> Closed: 初始状态

    state Closed {
        [*] --> NormalCount: 正常请求
        NormalCount --> FailureCount: 请求失败
        FailureCount --> NormalCount: 请求成功（重置计数）
    }

    state Open {
        [*] --> WaitTimeout: 等待熔断时长
        WaitTimeout --> HalfOpen: 超时到期
    }

    state HalfOpen {
        [*] --> ProbeRequest: 发送探测请求
        ProbeRequest --> BackToClosed: 探测成功
        ProbeRequest --> BackToOpen: 探测失败
    }

    Closed --> Open: 失败次数 >= 5
    Open --> HalfOpen: 60s 后
    HalfOpen --> Closed: 探测成功
    HalfOpen --> Open: 探测失败
```

### 9.3 熔断器实现

```python
# backend/mcp/circuit_breaker.py

import time
import asyncio
from enum import Enum
from typing import Dict, Any
from loguru import logger


class CircuitState(str, Enum):
    CLOSED = "closed"          # 正常
    OPEN = "open"              # 熔断
    HALF_OPEN = "half_open"    # 半开


class CircuitBreaker:
    """熔断器"""

    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        half_open_max_requests: int = 1,
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_requests = half_open_max_requests

        self.state: CircuitState = CircuitState.CLOSED
        self.failure_count: int = 0
        self.last_failure_time: float = 0.0
        self.half_open_requests: int = 0

    async def call(self, fn, *args, **kwargs):
        """包装函数调用，自动熔断"""
        if self.state == CircuitState.OPEN:
            if time.time() - self.last_failure_time >= self.recovery_timeout:
                logger.info(f"熔断器半开: {self.name}")
                self.state = CircuitState.HALF_OPEN
                self.half_open_requests = 0
            else:
                raise CircuitBreakerOpenError(
                    f"熔断器已打开: {self.name}"
                )

        if self.state == CircuitState.HALF_OPEN:
            if self.half_open_requests >= self.half_open_max_requests:
                raise CircuitBreakerOpenError(
                    f"熔断器半开已达最大探测数: {self.name}"
                )
            self.half_open_requests += 1

        try:
            result = await fn(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise

    def _on_success(self):
        """调用成功处理"""
        if self.state == CircuitState.HALF_OPEN:
            logger.info(f"熔断器恢复: {self.name}")
        self.state = CircuitState.CLOSED
        self.failure_count = 0

    def _on_failure(self):
        """调用失败处理"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        if (
            self.state == CircuitState.CLOSED
            and self.failure_count >= self.failure_threshold
        ):
            logger.warning(
                f"熔断器打开: {self.name} "
                f"failures={self.failure_count}/{self.failure_threshold}"
            )
            self.state = CircuitState.OPEN
        elif self.state == CircuitState.HALF_OPEN:
            logger.warning(f"熔断器半开探测失败，重新打开: {self.name}")
            self.state = CircuitState.OPEN


class CircuitBreakerOpenError(Exception):
    """熔断器打开异常"""
    pass
```

---

## 10. 权限模型

### 10.1 权限体系

MCP Tool 的权限与平台 RBAC 体系集成：

```
用户 → 角色 → 权限 → MCP Tool
```

### 10.2 权限定义

```python
# backend/mcp/permissions.py

from enum import Enum


class MCPPermissions(str, Enum):
    """MCP Tool 权限枚举"""

    # 采购相关
    PURCHASE_READ = "purchase:read"
    PURCHASE_WRITE = "purchase:write"

    # 合同相关
    CONTRACT_READ = "contract:read"
    CONTRACT_WRITE = "contract:write"

    # 发票相关
    INVOICE_READ = "invoice:read"
    INVOICE_WRITE = "invoice:write"

    # 供应商相关
    SUPPLIER_READ = "supplier:read"
    SUPPLIER_WRITE = "supplier:write"

    # 库存相关
    INVENTORY_READ = "inventory:read"
    INVENTORY_WRITE = "inventory:write"

    # 预算相关
    BUDGET_READ = "budget:read"
    BUDGET_WRITE = "budget:write"

    # 知识库相关
    KNOWLEDGE_READ = "knowledge:read"
    KNOWLEDGE_WRITE = "knowledge:write"

    # 文档相关
    DOCUMENT_READ = "document:read"
    DOCUMENT_WRITE = "document:write"
```

### 10.3 权限校验流程

```mermaid
sequenceDiagram
    participant GW as MCP Gateway
    participant AUTH as Auth Filter
    participant RBAC as RBAC Service
    participant REDIS as Redis

    GW->>AUTH: check_permission(user_id, tool_name)
    AUTH->>REDIS: get user_permissions:{user_id}

    alt 缓存命中
        REDIS-->>AUTH: permissions[]
    else 缓存未命中
        AUTH->>RBAC: get_user_permissions(user_id)
        RBAC-->>AUTH: permissions[]
        AUTH->>REDIS: set user_permissions:{user_id} (TTL 300s)
    end

    AUTH->>AUTH: 获取 tool 所需的 required_permissions
    AUTH->>AUTH: permissions ⊇ required_permissions ?

    alt 权限不足
        AUTH-->>GW: Permission Denied
    else 权限通过
        AUTH-->>GW: OK
    end
```

### 10.4 权限矩阵

| Role | erp.* | srm.* | inventory.* | budget.* | supplier.* | knowledge.* | ocr.* |
|------|-------|-------|-------------|----------|------------|-------------|-------|
| 超级管理员 | 全部 | 全部 | 全部 | 全部 | 全部 | 全部 | 全部 |
| 采购经理 | 全部 | 全部 | 全部 | 全部 | 全部 | 全部 | 全部 |
| 采购员 | read | read | read | read | read | read | read |
| 财务审计 | read | 无 | read | 全部 | 无 | read | read |
| 仓管员 | 无 | 无 | 全部 | 无 | 无 | read | 无 |
| 普通用户 | 无 | 无 | 无 | 无 | 无 | read | 无 |

---

## 11. 日志规范

### 11.1 日志级别

| 级别 | 使用场景 |
|------|---------|
| DEBUG | Tool 参数详情、缓存命中/未命中 |
| INFO | Tool 调用成功、缓存操作 |
| WARNING | 重试、限流命中、部分失败 |
| ERROR | Tool 调用失败、超时、熔断触发 |

### 11.2 日志格式

```python
# MCP Tool 调用日志格式
logger.info(
    "MCP Tool 调用 "
    "server={server} "
    "tool={tool} "
    "user_id={user_id} "
    "session_id={session_id} "
    "trace_id={trace_id} "
    "status={status} "
    "elapsed_ms={elapsed_ms:.1f} "
    "retry_count={retry_count} "
    "from_cache={from_cache} "
    "params_md5={params_md5}"
)

# 示例输出:
# MCP Tool 调用 server=erp tool=query_purchase_order user_id=10001
# session_id=sess_abc status=success elapsed_ms=125.5 retry_count=0
# from_cache=False params_md5=a1b2c3d4
```

### 11.3 审计日志

每次 MCP Tool 调用记录到 `mcp_audit_log` 表：

```sql
CREATE TABLE mcp_audit_log (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    trace_id VARCHAR(64) NOT NULL COMMENT '链路追踪ID',
    server_name VARCHAR(32) NOT NULL COMMENT 'MCP Server 名称',
    tool_name VARCHAR(64) NOT NULL COMMENT 'Tool 名称',
    caller_user_id VARCHAR(32) NOT NULL COMMENT '调用者用户ID',
    caller_session_id VARCHAR(64) NOT NULL COMMENT '调用者SessionID',
    params_json TEXT COMMENT '调用参数JSON',
    params_md5 VARCHAR(32) COMMENT '参数MD5（脱敏）',
    status VARCHAR(32) NOT NULL COMMENT '调用状态',
    success TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否成功',
    error_message TEXT COMMENT '错误信息',
    error_code VARCHAR(32) COMMENT '错误码',
    elapsed_ms DECIMAL(10,2) COMMENT '耗时（毫秒）',
    retry_count INT DEFAULT 0 COMMENT '重试次数',
    from_cache TINYINT(1) DEFAULT 0 COMMENT '是否来自缓存',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_trace_id (trace_id),
    INDEX idx_caller_user_id (caller_user_id),
    INDEX idx_server_tool (server_name, tool_name),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='MCP 审计日志';
```

---

## 12. 异常处理体系

### 12.1 MCP 错误码

```python
# backend/core/error_codes.py (MCP 扩展部分)

class MCPErrorCodes:
    """MCP 错误码（5000-5999）"""

    # 通用 MCP 错误 (5000-5009)
    MCP_CALL_ERROR = 5001
    """MCP Tool 调用失败"""

    MCP_TIMEOUT = 5002
    """MCP Tool 调用超时"""

    MCP_TOOL_NOT_FOUND = 5003
    """MCP Tool 未注册"""

    MCP_CIRCUIT_OPEN = 5004
    """熔断器已打开"""

    MCP_RATE_LIMITED = 5005
    """触发限流"""

    MCP_PERMISSION_DENIED = 5006
    """权限不足"""

    MCP_PARAM_INVALID = 5007
    """参数校验失败"""

    # ERP MCP 错误 (5010-5019)
    ERP_ORDER_NOT_FOUND = 5010
    """采购订单不存在"""

    ERP_CONTRACT_NOT_FOUND = 5011
    """合同不存在"""

    ERP_INVOICE_NOT_FOUND = 5012
    """发票不存在"""

    # SRM MCP 错误 (5020-5029)
    SRM_SUPPLIER_NOT_FOUND = 5020
    """供应商不存在"""

    SRM_PERFORMANCE_NOT_FOUND = 5021
    """供应商绩效数据不存在"""

    # Inventory MCP 错误 (5030-5039)
    INVENTORY_ITEM_NOT_FOUND = 5030
    """物料不存在"""

    INVENTORY_WAREHOUSE_NOT_FOUND = 5031
    """仓库不存在"""

    # Budget MCP 错误 (5040-5049)
    BUDGET_NOT_FOUND = 5040
    """预算记录不存在"""

    BUDGET_INSUFFICIENT = 5041
    """预算不足"""

    # Supplier MCP 错误 (5050-5059)
    SUPPLIER_EVALUATE_FAILED = 5050
    """供应商评估失败"""

    SUPPLIER_SCORE_NOT_FOUND = 5051
    """供应商评分不存在"""

    # Knowledge MCP 错误 (5060-5069)
    KNOWLEDGE_SEARCH_FAILED = 5060
    """知识库检索失败"""

    KNOWLEDGE_DOC_NOT_FOUND = 5061
    """知识文档不存在"""

    # OCR MCP 错误 (5070-5079)
    OCR_PARSE_FAILED = 5070
    """文档解析失败"""

    OCR_FILE_NOT_FOUND = 5071
    """OCR 文件不存在"""

    OCR_UNSUPPORTED_FORMAT = 5072
    """不支持的文档格式"""
```

### 12.2 MCP 异常类

```python
# backend/core/exceptions.py (MCP 扩展部分)

class MCPException(BusinessException):
    """MCP 通用异常基类"""
    pass


class MCPToolNotFoundError(MCPException):
    """MCP Tool 未找到"""
    pass


class MCPTimeoutError(MCPException):
    """MCP 调用超时"""
    pass


class MCPCircuitOpenError(MCPException):
    """熔断器打开"""
    pass


class MCPRateLimitError(MCPException):
    """触发限流"""
    pass


class MCPPermissionDeniedError(MCPException):
    """权限不足"""
    pass


class ERPOrderNotFoundError(MCPException):
    """ERP 订单不存在"""
    pass


class ERPSupplierNotFoundError(MCPException):
    """SRM 供应商不存在"""
    pass


class InventoryItemNotFoundError(MCPException):
    """库存物料不存在"""
    pass


class BudgetNotFoundError(MCPException):
    """预算不存在"""
    pass


class BudgetInsufficientError(MCPException):
    """预算不足"""
    pass


class KnowledgeSearchFailedError(MCPException):
    """知识库检索失败"""
    pass


class OCRParseFailedError(MCPException):
    """OCR 解析失败"""
    pass
```

---

## 13. 限流策略

### 13.1 限流配置

| 层级 | 策略 | 参数 |
|------|------|------|
| 全局 Gateway | Token Bucket | 1000 req/s |
| 单个 Tool | Token Bucket | 每个 Tool 独立配置 |
| 单个用户 | Token Bucket | 100 req/min |
| 单个 Session | Token Bucket | 50 req/min |

### 13.2 限流实现

```python
# backend/mcp/rate_limiter.py

import time
import asyncio
from typing import Dict
from loguru import logger


class TokenBucket:
    """令牌桶限流器"""

    def __init__(self, rate: float, capacity: int):
        """
        Args:
            rate: 令牌生成速率（个/秒）
            capacity: 桶容量
        """
        self.rate = rate
        self.capacity = capacity
        self.tokens = float(capacity)
        self.last_refill = time.monotonic()

    def _refill(self):
        """补充令牌"""
        now = time.monotonic()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
        self.last_refill = now

    def consume(self, tokens: int = 1) -> bool:
        """消费令牌"""
        self._refill()
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False


class MCPRateLimiter:
    """MCP 限流管理器"""

    def __init__(self):
        self._buckets: Dict[str, TokenBucket] = {}

    def get_bucket(self, key: str, rate: float, capacity: int) -> TokenBucket:
        """获取或创建令牌桶"""
        if key not in self._buckets:
            self._buckets[key] = TokenBucket(rate, capacity)
        return self._buckets[key]

    async def check(self, tool_name: str, user_id: str) -> bool:
        """检查是否允许调用"""
        # 检查 Tool 级别限流
        tool_key = f"tool:{tool_name}"
        tool_bucket = self._buckets.get(tool_key)
        if tool_bucket and not tool_bucket.consume():
            logger.warning(f"Tool 限流触发: {tool_name}")
            return False

        # 检查用户级别限流
        user_key = f"user:{user_id}"
        user_bucket = self.get_bucket(user_key, rate=100/60, capacity=100)
        if not user_bucket.consume():
            logger.warning(f"用户限流触发: user_id={user_id}")
            return False

        return True
```

---

## 14. 安全设计

### 14.1 安全措施清单

| 安全项 | 实现方式 |
|--------|----------|
| 认证 | 所有 MCP 调用携带 JWT Token，Gateway 层统一验证 |
| 鉴权 | 基于 RBAC 的细粒度 Tool 权限控制 |
| 参数校验 | JSON Schema 严格校验所有输入参数 |
| SQL 注入防护 | SQLAlchemy 参数化查询，禁止拼接 SQL |
| 敏感数据脱敏 | 审计日志中的参数使用 MD5 脱敏 |
| 传输安全 | 内部调用走内网，无需额外加密（Docker Network） |
| 数据隔离 | 基于 `tenant_id` 的多租户数据隔离 |
| 审计追踪 | 所有调用记录到 `mcp_audit_log` 表 |

### 14.2 敏感字段脱敏规则

| 字段类型 | 脱敏规则 |
|---------|---------|
| 密码 | 完全移除，不记录 |
| Token | 完全移除，不记录 |
| 手机号 | 中间 4 位替换为 `****` |
| 身份证号 | 中间 10 位替换为 `**********` |
| 银行卡号 | 仅保留后 4 位 |
| 金额 | 不脱敏（业务需要审计） |
| 参数 JSON | MD5 哈希存储 |

---

## 15. 性能要求

| 指标 | 目标值 | 测量方式 |
|------|--------|---------|
| MCP Gateway 路由延迟 | < 5ms | Gateway 内部计时 |
| 查询类 Tool 响应时间 (P95) | < 500ms | Tool 执行耗时统计 |
| 计算类 Tool 响应时间 (P95) | < 5s | Tool 执行耗时统计 |
| OCR 类 Tool 响应时间 (P95) | < 60s | Tool 执行耗时统计 |
| 缓存命中率 | > 80% | Redis INFO 统计 |
| 缓存命中响应时间 (P95) | < 20ms | Gateway 计时 |
| 并行批量调用 (3 个) | < 3s | Gateway batch_call 统计 |
| MCP Gateway TPS | > 500 req/s | 压力测试 |
| 熔断器触发恢复时间 | < 60s | 自动恢复 + 半开探测 |

---

## 16. 监控告警

### 16.1 监控指标

| 指标 | 告警阈值 | 说明 |
|------|---------|------|
| Tool 调用失败率 | > 5% (5min) | 按 Tool 统计 |
| Tool 调用 P95 延迟 | > 3x baseline | 按 Tool 统计 |
| 熔断器打开次数 | > 0 | 任意 MCP Server 熔断 |
| 限流触发次数 | > 100/min | 全局限流触发 |
| 缓存命中率 | < 60% (5min) | 缓存效果下降 |
| Gateway 错误率 | > 1% (5min) | 网关自身异常 |

### 16.2 健康检查

```python
# MCP Server 健康检查接口
async def health_check() -> Dict[str, Any]:
    """检查所有 MCP Server 状态"""
    return {
        "gateway": "healthy",
        "servers": {
            "erp": {"status": "healthy", "latency_ms": 12.5},
            "srm": {"status": "healthy", "latency_ms": 8.3},
            "inventory": {"status": "healthy", "latency_ms": 15.1},
            "budget": {"status": "healthy", "latency_ms": 9.7},
            "supplier": {"status": "healthy", "latency_ms": 22.4},
            "knowledge": {"status": "healthy", "latency_ms": 45.2},
            "ocr": {"status": "healthy", "latency_ms": 120.0},
        },
        "circuit_breakers": {
            "erp": "closed",
            "srm": "closed",
            "inventory": "closed",
            "budget": "closed",
            "supplier": "closed",
            "knowledge": "closed",
            "ocr": "closed",
        },
        "cache": {
            "hit_rate": 0.85,
            "size_mb": 256,
        },
    }
```

---

## 17. DTO 定义

```python
# backend/dto/mcp.py

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class MCPToolInfo(BaseModel):
    """MCP Tool 信息（用于 Tool 列表）"""
    name: str = Field(description="Tool 完整名称: erp.query_purchase_order")
    description: str = Field(description="Tool 描述")
    server_name: str = Field(description="所属 MCP Server")
    tool_name: str = Field(description="Tool 名称（不含前缀）")
    input_schema: Dict[str, Any] = Field(description="输入参数 JSON Schema")
    output_schema: Dict[str, Any] = Field(description="输出结果 JSON Schema")
    timeout: int = Field(description="超时时间（秒）")
    max_retries: int = Field(description="最大重试次数")
    cache_ttl: int = Field(description="缓存 TTL（秒），0 = 不缓存")
    required_permissions: List[str] = Field(description="所需权限列表")
    rate_limit: int = Field(description="每秒最大调用次数")


class MCPToolCallRequest(BaseModel):
    """MCP Tool 调用请求"""
    tool_name: str = Field(description="Tool 完整名称: erp.query_purchase_order")
    params: Dict[str, Any] = Field(description="调用参数")
    skip_cache: bool = Field(default=False, description="是否跳过缓存")


class MCPToolCallResponse(BaseModel):
    """MCP Tool 调用响应"""
    success: bool = Field(description="是否成功")
    status: str = Field(description="调用状态: success/failed/timeout/circuit_open/rate_limited/permission_denied/cache_hit")
    data: Optional[Dict[str, Any]] = Field(default=None, description="返回数据")
    error: Optional[str] = Field(default=None, description="错误信息")
    error_code: Optional[str] = Field(default=None, description="错误码")
    elapsed_ms: float = Field(description="耗时（毫秒）")
    retry_count: int = Field(default=0, description="重试次数")
    from_cache: bool = Field(default=False, description="是否来自缓存")
    timestamp: datetime = Field(description="响应时间戳")


class MCPHealthCheckResponse(BaseModel):
    """MCP 健康检查响应"""
    gateway: str = Field(description="Gateway 状态")
    servers: Dict[str, Dict[str, Any]] = Field(description="各 Server 状态")
    circuit_breakers: Dict[str, str] = Field(description="熔断器状态")
    cache: Dict[str, Any] = Field(description="缓存状态")


class MCPAuditLogEntry(BaseModel):
    """MCP 审计日志条目"""
    id: int = Field(description="日志 ID")
    trace_id: str = Field(description="链路追踪 ID")
    server_name: str = Field(description="MCP Server 名称")
    tool_name: str = Field(description="Tool 名称")
    caller_user_id: str = Field(description="调用者用户 ID")
    status: str = Field(description="调用状态")
    success: bool = Field(description="是否成功")
    elapsed_ms: float = Field(description="耗时")
    retry_count: int = Field(description="重试次数")
    from_cache: bool = Field(description="是否来自缓存")
    created_at: datetime = Field(description="创建时间")
```

---

## 18. 配置文件

### 18.1 MCP 相关配置项

```python
# backend/settings.py (MCP 相关配置扩展)

class MCPSettings:
    """MCP 平台配置"""

    # Gateway
    mcp_gateway_enabled: bool = True
    """MCP Gateway 是否启用"""

    mcp_gateway_port: int = 8100
    """MCP Gateway 管理端口"""

    # 重试
    mcp_default_max_retries: int = 3
    """默认最大重试次数"""

    mcp_retry_backoff_base: float = 1.0
    """重试退避基数（秒）"""

    mcp_retry_backoff_multiplier: float = 2.0
    """重试退避倍增因子"""

    mcp_retry_max_backoff: float = 10.0
    """最大退避时间（秒）"""

    # 超时
    mcp_default_timeout: int = 30
    """默认超时时间（秒）"""

    mcp_gateway_total_timeout: int = 180
    """Gateway 总超时（秒）"""

    # 缓存
    mcp_cache_enabled: bool = True
    """是否启用缓存"""

    mcp_cache_default_ttl: int = 60
    """默认缓存 TTL（秒）"""

    # 熔断
    mcp_circuit_breaker_enabled: bool = True
    """是否启用熔断器"""

    mcp_circuit_failure_threshold: int = 5
    """熔断失败阈值"""

    mcp_circuit_recovery_timeout: float = 60.0
    """熔断恢复超时（秒）"""

    # 限流
    mcp_rate_limit_enabled: bool = True
    """是否启用限流"""

    mcp_rate_limit_global: int = 1000
    """全局限流（req/s）"""

    mcp_rate_limit_per_user: int = 100
    """单用户限流（req/min）"""

    # 日志
    mcp_audit_log_enabled: bool = True
    """是否启用审计日志"""

    mcp_log_level: str = "INFO"
    """MCP 日志级别"""
```

### 18.2 .env 配置

```env
# ===== MCP 平台配置 =====

# Gateway
MCP_GATEWAY_ENABLED=true
MCP_GATEWAY_PORT=8100

# 重试
MCP_DEFAULT_MAX_RETRIES=3
MCP_RETRY_BACKOFF_BASE=1.0
MCP_RETRY_BACKOFF_MULTIPLIER=2.0
MCP_RETRY_MAX_BACKOFF=10.0

# 超时
MCP_DEFAULT_TIMEOUT=30
MCP_GATEWAY_TOTAL_TIMEOUT=180

# 缓存
MCP_CACHE_ENABLED=true
MCP_CACHE_DEFAULT_TTL=60

# 熔断
MCP_CIRCUIT_BREAKER_ENABLED=true
MCP_CIRCUIT_FAILURE_THRESHOLD=5
MCP_CIRCUIT_RECOVERY_TIMEOUT=60.0

# 限流
MCP_RATE_LIMIT_ENABLED=true
MCP_RATE_LIMIT_GLOBAL=1000
MCP_RATE_LIMIT_PER_USER=100

# 日志
MCP_AUDIT_LOG_ENABLED=true
MCP_LOG_LEVEL=INFO
```

---

## 19. AI Coding Constraints（代码生成约束）

```
1. 所有 MCP Tool 必须继承 BaseMCPTool 基类。
2. 所有 MCP Tool 必须使用 @register_mcp_tool 装饰器注册。
3. 所有 MCP Tool 必须定义完整的 input_schema 和 output_schema。
4. 所有 MCP Tool 必须先 validate_params 再 execute。
5. Sub Graph 严禁直接调用 MCP Tool，必须通过 MCP Gateway。
6. MCP Tool 严禁包含业务编排逻辑，只能做数据读写。
7. MCP Tool 的 timeout / max_retries / cache_ttl 必须在类属性中定义，不可写死在 execute() 中。
8. MCP Gateway 的 retry / cache / circuit_breaker 基于配置，不在代码中硬编码。
9. 所有 MCP Tool 调用必须记录审计日志到 mcp_audit_log 表。
10. 所有 MCP Tool 参数必须通过 JSON Schema 校验。
11. 所有 MCP Tool 返回必须遵循统一的 MCPToolResponse 格式。
12. MCP Server 文件命名: {server_name}_mcp.py（如 erp_mcp.py）。
13. MCP Tool 类命名: PascalCase + Tool 后缀（如 QueryPurchaseOrderTool）。
14. MCP Tool 完整名称格式: server_name.tool_name（如 erp.query_purchase_order）。
15. 禁止修改已冻结的 input_schema / output_schema。
16. 禁止在 MCP 层新增未在本文档中定义的 Tool。
```

---

## 20. 目录结构

```text
backend/mcp/
├── __init__.py                      # MCP 包初始化
├── gateway.py                       # MCP Gateway（Tool 注册与路由）
├── base.py                          # BaseMCPTool 定义
├── retry.py                         # 重试策略
├── cache.py                         # 缓存管理器
├── circuit_breaker.py               # 熔断器
├── rate_limiter.py                  # 限流器
├── permissions.py                   # 权限枚举
├── erp_mcp.py                       # ERP MCP
├── srm_mcp.py                       # SRM MCP
├── inventory_mcp.py                 # Inventory MCP
├── budget_mcp.py                    # Budget MCP
├── supplier_mcp.py                  # Supplier MCP
├── knowledge_mcp.py                 # Knowledge MCP
└── ocr_mcp.py                       # OCR MCP
```

---

## 21. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 MCP 平台架构定义 |
