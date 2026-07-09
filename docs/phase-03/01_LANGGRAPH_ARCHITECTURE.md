# 01 LangGraph 架构总览

> **文档版本:** v1.0
>
> **所属阶段:** Phase 03 — LangGraph Architecture
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 02 全部文档
>
> **后续文档:** 02_MAIN_GRAPH.md / 03_REQUIREMENT_GRAPH.md / 04_SUPPLIER_GRAPH.md / 05_CONTRACT_GRAPH.md / 06_THREE_WAY_MATCH_GRAPH.md / 07_PURCHASE_QA_GRAPH.md
>
> **冻结原则:** 本文档定义的 LangGraph 架构为最终版本，后续阶段不得修改 Graph 数量、调度方式、State 传递机制。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增 Graph。
严禁修改 Graph 数量（1 个 Main Graph + 4 个 Sub Graph）。
严禁修改 Main Graph 的 6 项职责。
严禁新增 Sub Graph 节点（每个 Sub Graph 固定 3-4 个节点）。
严禁修改 State Schema 核心字段。
严禁修改 Checkpoint 存储策略（Redis）。
严禁修改 Streaming 输出协议（SSE）。
严禁修改 Retry 重试策略。
严禁修改 State 传递机制。
所有 Graph 必须实现 Streaming + Checkpoint + Retry + Memory。
Graph 层禁止直接访问数据库。
Graph 层禁止包含 SQL 语句。
所有 MCP Tool 调用必须通过 MCP Gateway。
所有 Prompt 存储在 prompt/ 目录，禁止写死在 Python 代码中。
```

---

## 1. 文档目标

定义 Purchase AI Agent Platform 的 LangGraph 多层图架构，包括：

- Multi Graph 设计模式（Main Graph + 4 Sub Graph）
- Main Graph 与 Sub Graph 的通信协议
- State 传递与共享机制
- Checkpoint 持久化策略
- Streaming 流式架构
- Retry 重试策略
- Memory 记忆管理
- 异常处理体系
- MCP Gateway 集成规范

AI 依据本文档可生成完整 LangGraph 调度与管理代码。

---

## 2. Multi Graph 架构总览

### 2.1 架构图

```mermaid
graph TB
    subgraph "FastAPI Gateway"
        API["FastAPI<br/>POST /api/v1/chat/stream"]
    end

    subgraph "LangGraph Manager"
        MGR["GraphManager<br/>图注册、创建、销毁"]
    end

    subgraph "Main Graph — 调度层"
        SESSION["session_check<br/>会话校验"]
        LOGIN["login_check<br/>登录验证"]
        ROUTER["intent_router<br/>意图路由 (LLM)"]
        STREAM["stream_output<br/>流式输出"]
        CKPT["checkpoint_save<br/>Checkpoint 持久化"]
        MEMORY_NODE["memory_manager<br/>对话记忆管理"]
    end

    subgraph "Sub Graph 1: Requirement"
        REQ_CTX["context_prepare<br/>MCP 数据准备"]
        REQ_REASON["reasoning<br/>LLM 需求澄清"]
        REQ_FMT["result_format<br/>结果格式化"]
    end

    subgraph "Sub Graph 2: Supplier"
        SUP_CTX["context_prepare<br/>MCP 数据准备"]
        SUP_REASON["reasoning<br/>LLM 评估打分"]
        SUP_FMT["result_format<br/>结果格式化"]
    end

    subgraph "Sub Graph 3: Contract"
        CT_OCR["document_parse<br/>OCR 文档解析"]
        CT_EXT["field_extract<br/>关键字段提取"]
        CT_MATCH["match_compare<br/>三单匹配比对"]
        CT_RPT["report_generate<br/>差异报告生成"]
    end

    subgraph "Sub Graph 4: QA"
        QA_CTX["context_prepare<br/>RAG 知识检索"]
        QA_REASON["reasoning<br/>LLM 答案生成"]
        QA_FMT["result_format<br/>结果格式化"]
    end

    subgraph "Infrastructure"
        REDIS[("Redis<br/>Checkpoint<br/>Memory<br/>Session")]
        MCP_GW["MCP Gateway"]
    end

    API --> MGR
    MGR --> SESSION
    SESSION --> LOGIN
    LOGIN --> ROUTER
    ROUTER -->|"intent=requirement"| REQ_CTX
    ROUTER -->|"intent=supplier"| SUP_CTX
    ROUTER -->|"intent=contract"| CT_OCR
    ROUTER -->|"intent=qa"| QA_CTX
    REQ_CTX --> REQ_REASON --> REQ_FMT
    SUP_CTX --> SUP_REASON --> SUP_FMT
    CT_OCR --> CT_EXT --> CT_MATCH --> CT_RPT
    QA_CTX --> QA_REASON --> QA_FMT
    REQ_FMT --> STREAM
    SUP_FMT --> STREAM
    CT_RPT --> STREAM
    QA_FMT --> STREAM
    STREAM --> CKPT
    CKPT --> MEMORY_NODE
    MEMORY_NODE --> REDIS
    MEMORY_NODE --> MGR

    REQ_CTX -.->|MCP 调用| MCP_GW
    SUP_CTX -.->|MCP 调用| MCP_GW
    CT_OCR -.->|MCP 调用| MCP_GW
    CT_EXT -.->|MCP 调用| MCP_GW
    QA_CTX -.->|MCP 调用| MCP_GW

    REDIS -.->|Checkpoint| CKPT
    REDIS -.->|Memory| MEMORY_NODE
    REDIS -.->|Session| SESSION
```

### 2.2 架构层级职责

| 层级 | 模块 | 职责 | 限制 |
|------|------|------|------|
| L1 | GraphManager | 图注册、生命周期管理、异常统一处理 | 不参与业务逻辑 |
| L2 | Main Graph | 会话管理、登录验证、意图路由、流式输出、Checkpoint、Memory | 仅 6 项职责，禁止业务逻辑 |
| L3 | Sub Graph | 业务编排：需求澄清/供应商评估/三单匹配/智能问答 | 禁止访问数据库，通过 MCP 通信 |
| L4 | MCP Gateway | Tool 注册、路由分发、超时控制、熔断降级 | 禁止包含 Graph 编排逻辑 |

### 2.3 Graph 调用链路

```mermaid
sequenceDiagram
    participant FE as Vue3 前端
    participant API as FastAPI
    participant MGR as GraphManager
    participant MG as Main Graph
    participant SG as Sub Graph
    participant MCP as MCP Gateway
    participant EXT as 外部系统

    FE->>API: POST /api/v1/chat/stream (SSE)
    API->>MGR: create_graph(session_id)
    MGR->>MG: invoke(state)

    activate MG
    MG->>MG: session_check → 校验会话
    MG->>MG: login_check → 验证 JWT
    MG->>MG: intent_router → LLM 意图分类
    MG->>MG: route_to_sub_graph
    deactivate MG

    MG->>SG: sub_graph.invoke(state)
    activate SG
    loop 每个 Node 执行
        SG->>SG: node.execute()
        SG-->>MG: streaming_event(token)
        MG-->>API: SSE event: token
        API-->>FE: data: {"token":"..."}
        SG->>MCP: mcp_tool_call(tool_name, params)
        MCP->>EXT: 调用外部系统
        EXT-->>MCP: 返回数据
        MCP-->>SG: ToolResponse
    end
    SG-->>MG: sub_graph.done()
    deactivate SG

    MG->>MG: stream_output → 最终流式输出
    MG->>MG: checkpoint_save → 持久化状态
    MG->>MG: memory_manager → 更新对话记忆
    MG-->>API: SSE event: done
    API-->>FE: data: [DONE]
```

---

## 3. State 定义

### 3.1 全局 State（MainGraphState）

```python
# backend/graph/state/main_graph_state.py

from typing import TypedDict, List, Optional, Annotated, Dict, Any
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, AIMessage


class MainGraphState(TypedDict):
    """Main Graph 全局 State

    所有 Sub Graph 继承此 State。
    Sub Graph 只能读取不可修改的字段
    （除 messages / stream_buffer / error_code / error_message）。
    """
    # ===== 会话标识（只读） =====
    session_id: str
    user_id: str
    tenant_id: str

    # ===== 消息历史（可追加） =====
    messages: Annotated[List[BaseMessage], add_messages]

    # ===== 意图路由 =====
    intent: str
    intent_confidence: float

    # ===== 流式输出 =====
    stream_buffer: List[str]
    stream_output: str

    # ===== Checkpoint =====
    checkpoint_id: str
    last_node: str

    # ===== Memory =====
    memory_context: Dict[str, Any]

    # ===== 错误 =====
    error_code: str
    error_message: str

    # ===== 业务上下文（Sub Graph 读写） =====
    business_context: Dict[str, Any]
    mcp_results: List[Dict[str, Any]]

    # ===== 重试 =====
    retry_count: int
    max_retries: int
```

### 3.2 Sub Graph 基础 State

```python
# backend/graph/state/sub_graph_base_state.py

from typing import TypedDict, List, Optional, Annotated, Dict, Any
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class SubGraphBaseState(TypedDict):
    """Sub Graph 基础 State

    每个 Sub Graph 必须包含这些基础字段，
    并可根据业务需求扩展特有字段。
    """
    # ===== 继承自 MainGraphState =====
    session_id: str
    user_id: str
    tenant_id: str
    messages: Annotated[List[BaseMessage], add_messages]

    # ===== 业务数据 =====
    business_context: Dict[str, Any]
    mcp_results: List[Dict[str, Any]]

    # ===== 流式输出 =====
    stream_buffer: List[str]
    stream_output: str

    # ===== 节点执行状态 =====
    current_node: str
    node_results: Dict[str, Any]

    # ===== 重试 =====
    retry_count: int
    max_retries: int

    # ===== 错误 =====
    error_code: str
    error_message: str
```

### 3.3 State 字段权限矩阵

| 字段 | Main Graph | Sub Graph | 说明 |
|------|-----------|-----------|------|
| session_id | 读写 | 只读 | 由 Main Graph Session 节点设置 |
| user_id | 读写 | 只读 | 由 Main Graph Login 节点设置 |
| tenant_id | 读写 | 只读 | 由 Main Graph Login 节点设置 |
| messages | 读写 | 追加 | Sub Graph 可追加消息，不可修改已有消息 |
| intent | 读写 | 只读 | 由 Main Graph Intent Router 设置 |
| intent_confidence | 读写 | 只读 | 由 Main Graph Intent Router 设置 |
| stream_buffer | 读写 | 读写 | 所有节点均可追加流式片段 |
| stream_output | 读写 | 读写 | Sub Graph 设置最终输出，Main Graph 读取转发 |
| checkpoint_id | 读写 | 只读 | 由 Main Graph Checkpoint 节点设置 |
| last_node | 读写 | 读写 | 记录最后执行的节点名称 |
| memory_context | 读写 | 只读 | 由 Main Graph Memory 节点管理 |
| error_code | 读写 | 读写 | 任何节点可设置错误码 |
| error_message | 读写 | 读写 | 任何节点可设置错误信息 |
| business_context | 只读（初始化） | 读写 | Sub Graph 的私有业务数据空间 |
| mcp_results | 只读（汇总） | 追加 | Sub Graph 节点追加 MCP 返回结果 |
| retry_count | 读写 | 读写 | 跨节点重试计数 |
| max_retries | 只读 | 只读 | 固定值 3 |
| current_node | 只读 | 读写 | 记录当前执行节点 |
| node_results | 只读 | 读写 | 各节点执行结果字典 |

---

## 4. Main Graph 与 Sub Graph 通信协议

### 4.1 调用协议

```
Main Graph → Sub Graph:
  方式: StateGraph.add_node("sub_graph_name", sub_graph.compile())
  传递: state.copy() — 创建 State 浅拷贝传入 Sub Graph
  返回: state — Sub Graph 修改后的 State 回写至 Main Graph

Sub Graph → Main Graph:
  结果: state["stream_output"] — Sub Graph 的最终输出
  事件: on_chain_stream event — 实时 Streaming 事件
```

### 4.2 State 传递机制

```python
# backend/graph/manager/graph_manager.py

from typing import Dict, Any
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.redis import RedisSaver
from langgraph.store.memory import InMemoryStore
from loguru import logger


class GraphManager:
    """LangGraph 多图管理器"""

    def __init__(
        self,
        redis_url: str,
        checkpointer: RedisSaver,
        store: InMemoryStore,
    ):
        self.redis_url = redis_url
        self.checkpointer = checkpointer
        self.store = store

        # 注册 Main Graph
        self.main_graph: StateGraph = self._build_main_graph()

    def _build_main_graph(self) -> StateGraph:
        """构建 Main Graph"""
        from backend.graph.main.session_node import session_check_node
        from backend.graph.main.login_node import login_check_node
        from backend.graph.main.intent_router_node import intent_router_node
        from backend.graph.main.stream_node import stream_output_node
        from backend.graph.main.checkpoint_node import checkpoint_save_node
        from backend.graph.main.memory_node import memory_manager_node
        from backend.graph.sub.requirement_graph import build_requirement_graph
        from backend.graph.sub.supplier_graph import build_supplier_graph
        from backend.graph.sub.contract_graph import build_contract_graph
        from backend.graph.sub.purchase_qa_graph import build_purchase_qa_graph

        workflow = StateGraph(MainGraphState)

        # 添加 Main Graph 节点
        workflow.add_node("session_check", session_check_node)
        workflow.add_node("login_check", login_check_node)
        workflow.add_node("intent_router", intent_router_node)
        workflow.add_node("stream_output", stream_output_node)
        workflow.add_node("checkpoint_save", checkpoint_save_node)
        workflow.add_node("memory_manager", memory_manager_node)

        # 添加 Sub Graph 节点（编译为子图）
        workflow.add_node("requirement_graph", build_requirement_graph())
        workflow.add_node("supplier_graph", build_supplier_graph())
        workflow.add_node("contract_graph", build_contract_graph())
        workflow.add_node("purchase_qa_graph", build_purchase_qa_graph())

        # 设置入口
        workflow.set_entry_point("session_check")

        # 定义边
        workflow.add_edge("session_check", "login_check")
        workflow.add_edge("login_check", "intent_router")

        # 条件路由
        workflow.add_conditional_edges(
            "intent_router",
            self._route_intent,
            {
                "requirement": "requirement_graph",
                "supplier": "supplier_graph",
                "contract": "contract_graph",
                "qa": "purchase_qa_graph",
                "__error__": "__end__",
            },
        )

        # Sub Graph 完成后 → 流式输出
        workflow.add_edge("requirement_graph", "stream_output")
        workflow.add_edge("supplier_graph", "stream_output")
        workflow.add_edge("contract_graph", "stream_output")
        workflow.add_edge("purchase_qa_graph", "stream_output")

        # 流式输出 → Checkpoint → Memory → 结束
        workflow.add_edge("stream_output", "checkpoint_save")
        workflow.add_edge("checkpoint_save", "memory_manager")
        workflow.add_edge("memory_manager", END)

        return workflow.compile(checkpointer=self.checkpointer, store=self.store)

    @staticmethod
    def _route_intent(state: MainGraphState) -> str:
        """根据意图路由到对应 Sub Graph"""
        intent = state.get("intent", "")
        route_map = {
            "requirement": "requirement_graph",
            "supplier": "supplier_graph",
            "contract": "contract_graph",
            "qa": "purchase_qa_graph",
        }
        result = route_map.get(intent)
        if result is None:
            logger.error(f"未知意图，无法路由: intent={intent}")
            return "__error__"
        logger.info(f"意图路由: {intent} → {result}")
        return result

    async def invoke(
        self,
        user_input: str,
        session_id: str,
        user_id: str,
        tenant_id: str,
    ) -> Dict[str, Any]:
        """调用 Main Graph 执行完整流程"""
        initial_state: MainGraphState = {
            "session_id": session_id,
            "user_id": str(user_id),
            "tenant_id": str(tenant_id),
            "messages": [HumanMessage(content=user_input)],
            "intent": "",
            "intent_confidence": 0.0,
            "stream_buffer": [],
            "stream_output": "",
            "checkpoint_id": "",
            "last_node": "",
            "memory_context": {},
            "error_code": "",
            "error_message": "",
            "business_context": {},
            "mcp_results": [],
            "retry_count": 0,
            "max_retries": 3,
            "current_node": "",
            "node_results": {},
        }

        config = {
            "configurable": {
                "thread_id": session_id,
                "checkpoint_ns": f"tenant_{tenant_id}",
            }
        }

        return await self.main_graph.ainvoke(initial_state, config=config)

    async def stream(
        self,
        user_input: str,
        session_id: str,
        user_id: str,
        tenant_id: str,
    ):
        """流式调用 Main Graph"""
        initial_state: MainGraphState = {
            "session_id": session_id,
            "user_id": str(user_id),
            "tenant_id": str(tenant_id),
            "messages": [HumanMessage(content=user_input)],
            "intent": "",
            "intent_confidence": 0.0,
            "stream_buffer": [],
            "stream_output": "",
            "checkpoint_id": "",
            "last_node": "",
            "memory_context": {},
            "error_code": "",
            "error_message": "",
            "business_context": {},
            "mcp_results": [],
            "retry_count": 0,
            "max_retries": 3,
            "current_node": "",
            "node_results": {},
        }

        config = {
            "configurable": {
                "thread_id": session_id,
                "checkpoint_ns": f"tenant_{tenant_id}",
            }
        }

        async for event in self.main_graph.astream_events(
            initial_state,
            config=config,
            version="v2",
        ):
            yield event
```

---

## 5. Checkpoint 策略

### 5.1 存储选型

| 配置项 | 值 | 说明 |
|--------|-----|------|
| Checkpoint 后端 | Redis | LangGraph RedisSaver |
| Key 格式 | `checkpoint:{tenant_id}:{thread_id}:{namespace}` | 租户 + 线程隔离 |
| TTL | 3600 秒（1 小时） | 对话活跃期间的 Checkpoint 有效期 |
| 写入时机 | 每个 Node 执行完成后 | LangGraph 自动保存 |
| 读取时机 | 断点续传时 | 根据 thread_id 恢复状态 |

### 5.2 Checkpoint 配置

```python
# backend/graph/checkpoint/checkpoint_config.py

from langgraph.checkpoint.redis import RedisSaver
import redis.asyncio as redis


def create_redis_saver(redis_url: str, ttl: int = 3600) -> RedisSaver:
    """创建 Redis Checkpoint Saver

    Args:
        redis_url: Redis 连接地址
        ttl: Checkpoint 数据过期时间（秒）

    Returns:
        RedisSaver 实例
    """
    async_redis = redis.from_url(
        redis_url,
        decode_responses=True,
        max_connections=20,
    )
    saver = RedisSaver(async_redis)
    saver.ttl = ttl
    return saver
```

### 5.3 Checkpoint 数据流

```mermaid
sequenceDiagram
    participant MG as Main Graph
    participant CK as Checkpointer
    participant R as Redis

    MG->>MG: node.execute() → state 变化
    Note over MG: LangGraph 自动触发 save
    MG->>CK: put(config, checkpoint, metadata, new_versions)
    CK->>R: SET checkpoint:{tenant_id}:{thread_id}:{ns}
    CK->>R: EXPIRE checkpoint:{tenant_id}:{thread_id}:{ns} 3600
    R-->>CK: OK
    CK-->>MG: Checkpoint saved

    Note over MG: 断点续传场景
    MG->>CK: get_tuple(config)
    CK->>R: GET checkpoint:{tenant_id}:{thread_id}:{ns}
    R-->>CK: Checkpoint data
    CK-->>MG: CheckpointTuple (config, checkpoint, metadata)
    MG->>MG: 从断点恢复，继续执行
```

### 5.4 Checkpoint 命名空间设计

```
Namespace 格式: tenant_{tenant_id}:graph_type:{graph_name}

示例:
  tenant_1001:graph_type:main_graph
  tenant_1001:graph_type:requirement_graph
  tenant_1001:graph_type:supplier_graph
  tenant_1001:graph_type:contract_graph
  tenant_1001:graph_type:purchase_qa_graph

隔离保证:
  - 不同 tenant 之间的 Checkpoint 完全隔离
  - 同一 tenant 的不同对话（session_id/thread_id）互相隔离
  - Main Graph 和 Sub Graph 的 Checkpoint 使用相同 thread_id，但不同 namespace
```

---

## 6. Streaming 流式架构

### 6.1 整体流式架构

```mermaid
sequenceDiagram
    participant FE as Vue3 (SSE Client)
    participant API as FastAPI
    participant MGR as GraphManager
    participant MG as Main Graph
    participant LLM as DeepSeek API

    FE->>API: POST /api/v1/chat/stream
    Note over FE,API: Accept: text/event-stream

    loop 流式执行
        MG->>LLM: ChatCompletion (stream=True)
        LLM-->>MG: chunk (token)

        alt Node 执行事件
            MG-->>API: event: on_chain_start
            API-->>FE: SSE: graph_node
        end

        alt Token 生成
            MG-->>API: event: on_chat_model_stream
            API-->>FE: SSE: token
        end

        alt MCP Tool 调用
            MG-->>API: event: on_tool_start
            API-->>FE: SSE: tool_call
            MG->>MCP: tool_call()
            MCP-->>MG: result
            MG-->>API: event: on_tool_end
            API-->>FE: SSE: tool_result
        end
    end

    MG-->>API: event: on_chain_end
    API-->>FE: SSE: done
```

### 6.2 SSE 事件类型

| Event | 触发时机 | 数据结构 |
|-------|---------|---------|
| `session` | 会话创建/恢复 | `{"session_id": "xxx", "status": "active"}` |
| `intent` | 意图识别完成 | `{"intent": "requirement", "confidence": 0.92}` |
| `graph_node` | Node 开始/结束 | `{"node": "context_prepare", "status": "start/completed"}` |
| `token` | LLM 输出 Token | `{"token": "根", "index": 0}` |
| `tool_call` | MCP Tool 调用 | `{"tool": "erp.query_purchase_history", "args": {...}}` |
| `tool_result` | MCP Tool 返回 | `{"tool": "erp.query_purchase_history", "result": {...}}` |
| `thinking` | reasoning 节点内部思考 | `{"thought": "正在分析用户需求..."}` |
| `progress` | 执行进度 | `{"current": 2, "total": 4, "message": "正在查询库存数据"}` |
| `error` | 错误发生 | `{"code": "4001", "message": "..."}` |
| `done` | 流式结束 | `{"summary": "...", "checkpoint_id": "..."}` |

### 6.3 Streaming 配置

```python
# backend/graph/streaming/streaming_config.py

from langchain_core.callbacks import BaseCallbackHandler
from typing import Dict, Any


STREAMING_CONFIG = {
    # LLM Streaming
    "llm_streaming": True,
    "llm_temperature": 0.7,
    "llm_max_tokens": 4096,

    # Node 事件
    "emit_node_events": True,
    "emit_tool_events": True,

    # 进度通知
    "emit_progress": True,
    "progress_interval_seconds": 1.0,
}
```

### 6.4 FastAPI SSE 端点

```python
# backend/api/v1/chat.py

import json
from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
from loguru import logger

from backend.api.deps import get_current_user, get_graph_manager
from backend.graph.manager.graph_manager import GraphManager
from backend.dto.chat import ChatStreamRequest

router = APIRouter(prefix="/chat", tags=["AI 对话"])


@router.post("/stream")
async def chat_stream(
    request: ChatStreamRequest,
    current_user: dict = Depends(get_current_user),
    graph_manager: GraphManager = Depends(get_graph_manager),
):
    """AI 对话流式接口 (SSE)"""

    async def event_generator():
        try:
            async for event in graph_manager.stream(
                user_input=request.message,
                session_id=request.session_id,
                user_id=current_user["user_id"],
                tenant_id=current_user.get("tenant_id", "default"),
            ):
                event_type = event.get("event", "")

                if event_type == "on_chat_model_stream":
                    chunk = event.get("data", {}).get("chunk")
                    if chunk and hasattr(chunk, "content"):
                        yield {
                            "event": "token",
                            "data": json.dumps({
                                "token": chunk.content,
                            }, ensure_ascii=False),
                        }

                elif event_type == "on_tool_start":
                    tool_name = event.get("name", "")
                    tool_input = event.get("data", {}).get("input", {})
                    yield {
                        "event": "tool_call",
                        "data": json.dumps({
                            "tool": tool_name,
                            "args": tool_input,
                        }, ensure_ascii=False),
                    }

                elif event_type == "on_tool_end":
                    tool_output = event.get("data", {}).get("output", "")
                    yield {
                        "event": "tool_result",
                        "data": json.dumps({
                            "result": tool_output,
                        }, ensure_ascii=False),
                    }

                elif event_type == "on_chain_start":
                    node_name = event.get("name", "")
                    yield {
                        "event": "graph_node",
                        "data": json.dumps({
                            "node": node_name,
                            "status": "start",
                        }, ensure_ascii=False),
                    }

                elif event_type == "on_chain_end":
                    yield {
                        "event": "graph_node",
                        "data": json.dumps({"status": "completed"}),
                    }

            yield {
                "event": "done",
                "data": json.dumps({"status": "completed"}),
            }

        except Exception as e:
            logger.error(f"Stream 异常: {e}")
            yield {
                "event": "error",
                "data": json.dumps({
                    "code": "4001",
                    "message": str(e),
                }),
            }

    return EventSourceResponse(event_generator())
```

---

## 7. Retry 重试策略

### 7.1 重试分层

```mermaid
flowchart TD
    A[Node 执行开始] --> B{执行结果}
    B -->|成功| C[继续下一 Node]
    B -->|LLM 调用失败| D{retry_count < max_retries?}
    D -->|是| E[retry_count += 1]
    E --> F[等待退避时间]
    F --> A
    D -->|否| G[记录 error_code / error_message]
    G --> H[进入 error_handler]
    H --> I[返回降级结果]
    B -->|MCP 调用超时| J{retry_count < max_retries?}
    J -->|是| K[retry_count += 1]
    K --> L[等待退避时间]
    L --> A
    J -->|否| G
    B -->|State 异常| M[直接报错，不重试]
    M --> G
```

### 7.2 重试参数（固定，不可修改）

| 参数 | 值 | 说明 |
|------|----|------|
| max_retries | 3 | 最大重试次数 |
| retry_backoff_base | 2.0 | 退避基数（指数退避） |
| retry_backoff_max | 30.0 | 最大退避时间（秒） |
| retry_on_timeout | True | 超时异常是否重试 |
| retry_on_connection_error | True | 连接异常是否重试 |
| retry_on_http_5xx | True | HTTP 5xx 是否重试 |
| retry_on_http_4xx | False | HTTP 4xx 不重试（参数错误不重试） |

### 7.3 重试实现

```python
# backend/graph/retry/retry_handler.py

import asyncio
from typing import Callable, Any, TypeVar, Optional
from functools import wraps
from loguru import logger

T = TypeVar("T")

MAX_RETRIES = 3
BACKOFF_BASE = 2.0
BACKOFF_MAX = 30.0


class RetryableError(Exception):
    """可重试异常标记"""
    pass


class NonRetryableError(Exception):
    """不可重试异常标记"""
    pass


async def retry_with_backoff(
    func: Callable[..., Any],
    *args: Any,
    max_retries: int = MAX_RETRIES,
    retry_count: int = 0,
    **kwargs: Any,
) -> Any:
    """指数退避重试执行

    Args:
        func: 要执行的异步函数
        max_retries: 最大重试次数
        retry_count: 当前重试计数（由 state 传入）
        *args, **kwargs: 传递给 func 的参数

    Returns:
        func 的返回值

    Raises:
        NonRetryableError: 不可重试异常
        Exception: 超出最大重试次数
    """
    current_retry = retry_count
    last_exception: Optional[Exception] = None

    for attempt in range(current_retry, max_retries + 1):
        try:
            result = await func(*args, **kwargs)
            logger.debug(f"函数执行成功: {func.__name__}, attempt={attempt}")
            return result

        except RetryableError as e:
            last_exception = e
            wait_time = min(BACKOFF_BASE ** attempt, BACKOFF_MAX)
            logger.warning(
                f"可重试异常, 第 {attempt + 1}/{max_retries} 次尝试, "
                f"等待 {wait_time:.1f}s: {e}"
            )
            await asyncio.sleep(wait_time)

        except NonRetryableError as e:
            logger.error(f"不可重试异常: {e}")
            raise

        except Exception as e:
            last_exception = e
            wait_time = min(BACKOFF_BASE ** attempt, BACKOFF_MAX)
            logger.warning(
                f"未知异常, 第 {attempt + 1}/{max_retries} 次尝试, "
                f"等待 {wait_time:.1f}s: {e}"
            )
            await asyncio.sleep(wait_time)

    logger.error(f"函数超过最大重试次数: {func.__name__}, max_retries={max_retries}")
    raise last_exception or Exception("超过最大重试次数")
```

---

## 8. Memory 记忆管理

### 8.1 Memory 架构

```mermaid
flowchart TB
    subgraph "Main Graph Memory Node"
        MEM_NODE["memory_manager_node"]
        CONT_WIN["上下文窗口<br/>最近 N 轮对话"]
        SUMMARIZE["对话摘要<br/>早期对话压缩"]
        RETRIEVE["记忆检索<br/>Redis 读取"]
        STORE["记忆存储<br/>Redis 写入"]
    end

    subgraph "Redis"
        REDIS_MEM["memory:{tenant_id}:{user_id}:{session_id}"]
        REDIS_SUMMARY["summary:{tenant_id}:{user_id}:{session_id}"]
    end

    MEM_NODE --> RETRIEVE
    RETRIEVE --> REDIS_MEM
    RETRIEVE --> CONT_WIN
    MEM_NODE --> SUMMARIZE
    SUMMARIZE --> REDIS_SUMMARY
    MEM_NODE --> STORE
    STORE --> REDIS_MEM
```

### 8.2 Memory 配置（固定，不可修改）

| 参数 | 值 | 说明 |
|------|----|------|
| context_window_size | 10 | 保留最近 N 轮对话 |
| summary_trigger_rounds | 20 | 超过此轮数触发摘要压缩 |
| summary_max_length | 500 | 摘要最大字符数 |
| memory_store_type | Redis | 记忆存储后端 |
| memory_key_format | `memory:{tenant_id}:{user_id}:{session_id}` | Redis Key 格式 |
| memory_ttl | 86400 秒（24 小时） | 记忆过期时间 |

### 8.3 Memory 实现

```python
# backend/graph/memory/memory_manager.py

import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import redis.asyncio as redis
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from loguru import logger


class GraphMemoryManager:
    """Graph 记忆管理器

    负责:
    1. 多轮对话上下文窗口管理
    2. 早期对话自动摘要压缩
    3. 记忆持久化至 Redis
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.context_window_size: int = 10
        self.summary_trigger_rounds: int = 20
        self.summary_max_length: int = 500
        self.memory_ttl: int = 86400  # 24 小时

    def _memory_key(self, tenant_id: str, user_id: str, session_id: str) -> str:
        return f"memory:{tenant_id}:{user_id}:{session_id}"

    def _summary_key(self, tenant_id: str, user_id: str, session_id: str) -> str:
        return f"summary:{tenant_id}:{user_id}:{session_id}"

    async def get_context(
        self,
        tenant_id: str,
        user_id: str,
        session_id: str,
    ) -> Dict[str, Any]:
        """获取对话上下文"""
        key = self._memory_key(tenant_id, user_id, session_id)
        data = await self.redis.get(key)
        if data:
            return json.loads(data)
        return {
            "messages": [],
            "summary": "",
            "round_count": 0,
            "created_at": datetime.now().isoformat(),
        }

    async def save_context(
        self,
        tenant_id: str,
        user_id: str,
        session_id: str,
        messages: List[Dict[str, Any]],
    ) -> None:
        """保存对话上下文"""
        key = self._memory_key(tenant_id, user_id, session_id)
        context = await self.get_context(tenant_id, user_id, session_id)

        # 追加消息
        context["messages"].extend(messages)
        context["round_count"] = len(context["messages"]) // 2

        # 超过窗口大小，滑动截取
        max_messages = self.context_window_size * 2  # 每轮包含 user + assistant
        if len(context["messages"]) > max_messages:
            context["messages"] = context["messages"][-max_messages:]

        # 触发摘要压缩
        if context["round_count"] >= self.summary_trigger_rounds:
            context["summary"] = await self._generate_summary(context["messages"])

        await self.redis.setex(key, self.memory_ttl, json.dumps(context, ensure_ascii=False))
        logger.debug(f"记忆保存成功: {key}, rounds={context['round_count']}")

    async def _generate_summary(self, messages: List[Dict[str, Any]]) -> str:
        """生成对话摘要（保留核心信息）"""
        # 简要摘要策略：取前 500 字符
        text = json.dumps(messages, ensure_ascii=False)
        return text[:self.summary_max_length] if len(text) > self.summary_max_length else text

    async def clear_context(
        self,
        tenant_id: str,
        user_id: str,
        session_id: str,
    ) -> None:
        """清除对话上下文（新建对话时调用）"""
        key = self._memory_key(tenant_id, user_id, session_id)
        summary_key = self._summary_key(tenant_id, user_id, session_id)
        await self.redis.delete(key, summary_key)
        logger.info(f"记忆已清除: session_id={session_id}")
```

---

## 9. MCP Gateway 集成

### 9.1 MCP Gateway 调用接口

```python
# backend/graph/mcp/mcp_gateway.py

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger


@dataclass
class MCPToolCall:
    """MCP Tool 调用定义"""
    server_name: str
    tool_name: str
    params: Dict[str, Any] = field(default_factory=dict)
    timeout: int = 30
    retry_count: int = 0


@dataclass
class MCPToolResult:
    """MCP Tool 返回结果"""
    server_name: str
    tool_name: str
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    elapsed_ms: float = 0.0
    called_at: str = field(default_factory=lambda: datetime.now().isoformat())


class MCPGateway:
    """MCP 工具网关（Graph 层调用入口）"""

    def __init__(self, mcp_registry: Dict[str, Any]):
        self.registry = mcp_registry
        self.default_timeout: int = 30

    async def call(self, call: MCPToolCall) -> MCPToolResult:
        """调用指定 MCP Tool

        Args:
            call: MCP 调用定义

        Returns:
            MCPToolResult: 调用结果
        """
        full_tool_name = f"{call.server_name}.{call.tool_name}"
        start = datetime.now()

        try:
            server = self.registry.get(call.server_name)
            if not server:
                return MCPToolResult(
                    server_name=call.server_name,
                    tool_name=call.tool_name,
                    success=False,
                    error=f"MCP Server 未注册: {call.server_name}",
                )

            result = await server.call_tool(call.tool_name, call.params)
            elapsed = (datetime.now() - start).total_seconds() * 1000

            logger.info(
                f"MCP 调用成功: {full_tool_name}, "
                f"耗时={elapsed:.0f}ms"
            )

            return MCPToolResult(
                server_name=call.server_name,
                tool_name=call.tool_name,
                success=True,
                data=result,
                elapsed_ms=elapsed,
            )

        except Exception as e:
            elapsed = (datetime.now() - start).total_seconds() * 1000
            logger.error(f"MCP 调用失败: {full_tool_name}, 耗时={elapsed:.0f}ms, error={e}")
            return MCPToolResult(
                server_name=call.server_name,
                tool_name=call.tool_name,
                success=False,
                error=str(e),
                elapsed_ms=elapsed,
            )

    async def batch_call(self, calls: List[MCPToolCall]) -> List[MCPToolResult]:
        """批量并行调用 MCP Tools

        Args:
            calls: 多个 MCP 调用定义

        Returns:
            List[MCPToolResult]: 批量调用结果
        """
        import asyncio
        tasks = [self.call(c) for c in calls]
        return await asyncio.gather(*tasks)
```

### 9.2 MCP 调用模式

| 模式 | 场景 | 说明 |
|------|------|------|
| 单次调用 | 查询单个数据源 | 如 `erp.query_purchase_history` |
| 并行调用 | 查询多个独立数据源 | 如同时调用 `inventory.query_stock` + `budget.check_budget` |
| 串行调用 | 后一调用依赖前一调用结果 | 先 `ocr.parse_document` → 再 `erp.query_contract` |
| 条件调用 | 根据条件决定是否调用 | 如推理结果需要时才调用 MCP |

---

## 10. 异常处理体系

### 10.1 Graph 异常分类

| 异常类别 | 错误码前缀 | 处理策略 | 示例 |
|----------|-----------|---------|------|
| Session 异常 | 4001-4099 | 返回错误，引导重新登录 | session_id 过期 |
| Intent Router 异常 | 4010-4019 | 返回错误，提示用户明确意图 | 意图置信度 < 0.5 |
| LLM 调用异常 | 4020-4029 | 重试 3 次后降级 | DeepSeek API 超时 |
| MCP 调用异常 | 4030-4039 | 重试 3 次后返回降级结果 | ERP MCP 连接失败 |
| State 数据异常 | 4040-4049 | 直接报错，不重试 | state 缺失必填字段 |
| Sub Graph 异常 | 4050-4059 | 记录日志，返回部分结果 | 业务逻辑执行失败 |

### 10.2 错误状态码

```python
# backend/graph/exceptions.py

class GraphErrorCode:
    """Graph 层错误码定义"""
    # Session
    SESSION_EXPIRED = "4001"
    SESSION_INVALID = "4002"

    # Intent Router
    INTENT_LOW_CONFIDENCE = "4010"
    INTENT_UNKNOWN = "4011"

    # LLM
    LLM_TIMEOUT = "4020"
    LLM_RATE_LIMIT = "4021"
    LLM_CONTENT_FILTER = "4022"
    LLM_INVALID_RESPONSE = "4023"

    # MCP
    MCP_TIMEOUT = "4030"
    MCP_CONNECTION_ERROR = "4031"
    MCP_SERVER_NOT_FOUND = "4032"
    MCP_PERMISSION_DENIED = "4033"

    # State
    STATE_FIELD_MISSING = "4040"
    STATE_TYPE_ERROR = "4041"

    # Sub Graph
    SUB_GRAPH_EXECUTION_ERROR = "4050"
```

### 10.3 异常处理节点

```python
# backend/graph/main/error_handler_node.py

from backend.graph.state.main_graph_state import MainGraphState
from backend.graph.exceptions import GraphErrorCode
from loguru import logger


async def error_handler_node(state: MainGraphState) -> MainGraphState:
    """统一异常处理节点

    根据 error_code 决定处理策略：
    - LLM 异常 → 返回友好提示
    - MCP 异常 → 返回降级结果
    - Session 异常 → 标记需要重新登录
    """
    error_code = state.get("error_code", "")
    error_message = state.get("error_message", "")

    logger.error(f"Graph 异常处理: code={error_code}, message={error_message}")

    if error_code.startswith("400"):  # Session
        state["stream_output"] = "会话已过期，请重新登录。"
        state["messages"] = state.get("messages", [])

    elif error_code.startswith("401"):  # Intent
        state["stream_output"] = "抱歉，我无法理解您的意图。请尝试更明确的描述。"

    elif error_code.startswith("402"):  # LLM
        state["stream_output"] = "AI 服务暂时不可用，请稍后重试。"

    elif error_code.startswith("403"):  # MCP
        state["stream_output"] = f"数据服务暂时不可用: {error_message}"

    else:
        state["stream_output"] = f"处理异常: {error_message}"

    return state
```

---

## 11. Graph 生命周期

### 11.1 完整生命周期

```mermaid
stateDiagram-v2
    [*] --> Created: GraphManager.create_graph()
    Created --> Initializing: State 初始化
    Initializing --> Running: invoke / stream 调用
    Running --> Checkpointing: 每个 Node 执行后
    Checkpointing --> Running: 继续下一 Node
    Running --> Completed: 所有 Node 完成
    Running --> Error: 异常发生
    Error --> Retrying: retry_count < max_retries
    Retrying --> Running: 重试当前 Node
    Error --> Failed: 超过最大重试
    Running --> Interrupted: 断点续传触发
    Interrupted --> Checkpointing: 保存当前状态
    Checkpointing --> Resumed: 下次请求恢复
    Resumed --> Running: 从断点继续
    Completed --> [*]: 返回结果
    Failed --> [*]: 返回错误
```

### 11.2 生命周期事件

| 事件 | 说明 | 日志级别 |
|------|------|---------|
| CREATE | Graph 实例创建 | INFO |
| INVOKE | Graph 开始执行 | INFO |
| NODE_START | Node 开始执行 | DEBUG |
| NODE_END | Node 执行完成 | DEBUG |
| CHECKPOINT | Checkpoint 保存 | DEBUG |
| RETRY | 重试触发 | WARNING |
| ERROR | 异常发生 | ERROR |
| COMPLETE | Graph 执行完成 | INFO |
| DESTROY | Graph 实例销毁 | INFO |

---

## 12. 性能要求

| 指标 | 目标值 | 测量方式 |
|------|--------|---------|
| Graph 冷启动时间 | < 500ms | 从 invoke 到首个 Node 执行 |
| Node 间切换延迟 | < 10ms | State 传递与 Edge 路由 |
| Sub Graph 执行时间 | < 30s | 从入口到出口的总时间 |
| Streaming 首 Token 延迟 | < 2s | 从 LLM 调用到首个 Token 输出 |
| Checkpoint 写入延迟 | < 50ms | Redis SET 操作耗时 |
| Memory 读取延迟 | < 100ms | Redis GET 操作耗时 |
| 并发 Graph 实例 | 支持 100 | 并发 invoke 数量 |
| Memory 占用上限 | 512MB / Graph 实例 | 超限触发 GC |

---

## 13. 安全约束

| 安全项 | 实现方式 |
|--------|----------|
| State 隔离 | 不同 session_id 完全隔离 |
| 租户隔离 | checkpoint_ns 按 tenant_id 命名 |
| Prompt 注入防护 | 所有用户输入经过 sanitize |
| Token 泄露防护 | streaming events 不包含敏感信息 |
| Checkpoint 访问控制 | 仅相同 tenant_id 可读取 |
| Memory 隐私 | 用户登出后支持 memory 清除 |
| MCP 调用鉴权 | 通过 MCP Gateway 统一鉴权 |

---

## 14. 目录结构

```
backend/graph/
├── __init__.py
├── state/
│   ├── __init__.py
│   ├── main_graph_state.py          # MainGraphState 定义
│   └── sub_graph_base_state.py      # SubGraphBaseState 定义
├── manager/
│   ├── __init__.py
│   └── graph_manager.py             # GraphManager 多图管理器
├── main/
│   ├── __init__.py
│   ├── session_node.py              # Session 校验节点
│   ├── login_node.py                # Login 验证节点
│   ├── intent_router_node.py        # 意图路由节点
│   ├── stream_node.py               # 流式输出节点
│   ├── checkpoint_node.py           # Checkpoint 节点
│   ├── memory_node.py               # Memory 管理节点
│   └── error_handler_node.py        # 异常处理节点
├── sub/
│   ├── __init__.py
│   ├── requirement_graph.py         # 采购需求澄清 Sub Graph
│   ├── supplier_graph.py            # 供应商评估 Sub Graph
│   ├── contract_graph.py            # 三单匹配 Sub Graph
│   └── purchase_qa_graph.py         # 采购问答 Sub Graph
├── mcp/
│   ├── __init__.py
│   └── mcp_gateway.py               # MCP Gateway 调用封装
├── streaming/
│   ├── __init__.py
│   └── streaming_config.py          # Streaming 配置
├── checkpoint/
│   ├── __init__.py
│   └── checkpoint_config.py         # Checkpoint 配置
├── memory/
│   ├── __init__.py
│   └── memory_manager.py            # Memory 管理器
├── retry/
│   ├── __init__.py
│   └── retry_handler.py             # 重试处理器
└── exceptions.py                    # Graph 层异常定义
```

---

## 15. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 LangGraph 架构定义 |
