# 02 Main Graph 设计

> **文档版本:** v1.0
>
> **所属阶段:** Phase 03 — LangGraph Architecture
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 02 全部文档 / 01_LANGGRAPH_ARCHITECTURE.md
>
> **冻结原则:** Main Graph 节点数量（6 个）、职责范围、State Schema 不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增 Main Graph 节点（固定 6 个）。
严禁修改 Main Graph 的 6 项职责。
严禁在 Main Graph 中添加业务逻辑。
严禁在 Main Graph 中访问数据库。
严禁在 Main Graph 中包含 SQL。
严禁在 Main Graph 中直接调用 MCP Tool。
严禁修改 State Schema 核心字段类型与名称。
严禁修改条件路由逻辑（4 种意图）。
严禁修改 Checkpoint 存储后端（Redis）。
```

---

## 1. 文档目标

定义 Main Graph 的完整设计，包括：

- 6 个节点的功能、输入、输出、异常处理
- 完整的 State 定义
- 条件路由逻辑与 Prompt 模板
- Session / Login / Intent Router / Streaming / Checkpoint / Memory 节点实现
- DTO 定义
- Mermaid 流程图

---

## 2. Main Graph 职责限定

Main Graph 的职责严格限定为以下 6 项：

| 序号 | 职责 | 节点名称 | 说明 |
|------|------|---------|------|
| 1 | Session | `session_check` | 会话生命周期管理（创建/恢复/过期） |
| 2 | Login | `login_check` | 用户登录态校验（JWT Token 验证） |
| 3 | Intent Router | `intent_router` | 基于用户输入进行意图分类，路由到对应 Sub Graph |
| 4 | Streaming | `stream_output` | 流式输出 Token，通过 SSE 推送到前端 |
| 5 | Checkpoint | `checkpoint_save` | Graph 执行状态快照，支持断点续传 |
| 6 | Memory | `memory_manager` | 跨轮次对话记忆管理 |

---

## 3. Main Graph 流程图

```mermaid
stateDiagram-v2
    [*] --> SessionCheck: 用户请求
    state SessionCheck {
        [*] --> CheckSession: 检查会话
        CheckSession --> SessionValid: 会话有效
        CheckSession --> SessionInvalid: 会话无效/过期
        SessionInvalid --> CreateSession: 创建新会话
        CreateSession --> SessionValid
    }
    SessionCheck --> LoginCheck: 会话已就绪
    state LoginCheck {
        [*] --> VerifyJWT: 验证 JWT
        VerifyJWT --> LoginValid: Token 有效
        VerifyJWT --> LoginInvalid: Token 无效/过期
    }
    LoginCheck --> IntentRouter: 登录已验证
    LoginCheck --> AuthFail: 登录失败
    state IntentRouter {
        [*] --> AnalyzeIntent: LLM 意图分析
        AnalyzeIntent --> IntentDetermined: intent + confidence
    }
    IntentRouter --> RequirementGraph: intent=requirement
    IntentRouter --> SupplierGraph: intent=supplier
    IntentRouter --> ContractGraph: intent=contract
    IntentRouter --> QAGraph: intent=qa
    IntentRouter --> UnknownIntent: 意图不明确

    state RequirementGraph {
        [*] --> ReqExecute
        ReqExecute --> ReqDone
    }
    state SupplierGraph {
        [*] --> SupExecute
        SupExecute --> SupDone
    }
    state ContractGraph {
        [*] --> CtExecute
        CtExecute --> CtDone
    }
    state QAGraph {
        [*] --> QaExecute
        QaExecute --> QaDone
    }

    ReqDone --> StreamingOutput
    SupDone --> StreamingOutput
    CtDone --> StreamingOutput
    QaDone --> StreamingOutput
    UnknownIntent --> StreamingOutput

    state StreamingOutput {
        [*] --> FormatTokens: 格式化 Token
        FormatTokens --> EmitSSE: 发送 SSE 事件
    }
    StreamingOutput --> CheckpointSave
    state CheckpointSave {
        [*] --> SerializeState: 序列化 State
        SerializeState --> WriteRedis: 写入 Redis
    }
    CheckpointSave --> MemoryManager
    state MemoryManager {
        [*] --> UpdateContext: 更新对话上下文
        UpdateContext --> TrimWindow: 滑动窗口裁剪
    }
    MemoryManager --> [*]: 完成
    AuthFail --> [*]: 返回错误
```

---

## 4. State 定义

### 4.1 完整 State Schema

```python
# backend/graph/state/main_graph_state.py

from typing import TypedDict, List, Optional, Annotated, Dict, Any
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage


class MainGraphState(TypedDict, total=False):
    """Main Graph 全局 State

    字段说明:
    - 只读字段: session_id, user_id, tenant_id
      (由 Session/Login 节点设置后，后续节点只读)
    - 追加字段: messages, stream_buffer, mcp_results
      (使用 Annotated + add_messages 实现追加语义)
    - 读写字段: 其他字段均可读写
    """

    # ===== 会话标识 =====
    session_id: str
    """会话唯一标识，由 session_check 节点创建或恢复"""

    user_id: str
    """当前登录用户 ID，由 login_check 节点设置"""

    tenant_id: str
    """租户 ID，由 login_check 节点设置，用于数据隔离"""

    # ===== 消息历史 =====
    messages: Annotated[List[BaseMessage], add_messages]
    """全量消息历史，自动累加（LangGraph 内置 reducer）"""

    # ===== 意图路由 =====
    intent: str
    """意图分类结果: requirement | supplier | contract | qa | unknown"""

    intent_confidence: float
    """意图置信度: 0.0 ~ 1.0，低于 0.6 视为 unknown"""

    # ===== 流式输出 =====
    stream_buffer: List[str]
    """流式 Token 缓冲区"""

    stream_output: str
    """最终拼接的完整输出"""

    # ===== Checkpoint =====
    checkpoint_id: str
    """Checkpoint 唯一标识"""

    last_node: str
    """最后执行的节点名称，用于断点续传"""

    # ===== Memory =====
    memory_context: Dict[str, Any]
    """对话记忆上下文，包含历史摘要、关键信息等"""

    # ===== 错误信息 =====
    error_code: str
    """错误码（空字符串表示无错误）"""

    error_message: str
    """错误描述（空字符串表示无错误）"""

    # ===== 业务上下文 =====
    business_context: Dict[str, Any]
    """业务上下文数据空间，Sub Graph 内使用"""

    mcp_results: List[Dict[str, Any]]
    """MCP 调用结果列表"""

    # ===== 重试控制 =====
    retry_count: int
    """当前重试次数，初始值 0"""

    max_retries: int
    """最大重试次数，固定值 3"""

    # ===== 节点执行追踪 =====
    current_node: str
    """当前执行节点名称"""

    node_results: Dict[str, Any]
    """各节点执行结果字典，key=node_name, value=result"""
```

### 4.2 State 初始化

```python
# backend/graph/manager/graph_manager.py (片段)

def _build_initial_state(
    session_id: str,
    user_id: str,
    tenant_id: str,
    user_input: str,
) -> MainGraphState:
    """构建 Main Graph 初始 State"""
    return {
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
```

---

## 5. Node 详细设计

### 5.1 Session Check Node

**功能:** 校验或创建用户会话

**职责:**
- 从 state 中获取 session_id
- 验证 session_id 在 Redis 中是否存在且有效
- 若不存在或已过期，创建新会话
- 返回 session 状态

```python
# backend/graph/main/session_node.py

from typing import Dict, Any
from datetime import datetime, timedelta
import uuid
import redis.asyncio as redis
from loguru import logger
from backend.graph.state.main_graph_state import MainGraphState
from backend.graph.exceptions import GraphErrorCode


async def session_check_node(
    state: MainGraphState,
    redis_client: redis.Redis,
) -> MainGraphState:
    """Session 校验节点

    校验逻辑:
    1. 如果 session_id 为空 → 创建新会话
    2. 如果 session_id 非空 → 检查 Redis 中是否存在
    3. 存在 → 恢复会话
    4. 不存在 → 创建新会话

    Redis Key: session:{tenant_id}:{session_id}
    Session TTL: 3600 秒
    """
    session_id = state.get("session_id", "")
    tenant_id = state.get("tenant_id", "default")
    user_id = state.get("user_id", "")

    if session_id:
        # 已有 session_id，校验是否存在
        session_key = f"session:{tenant_id}:{session_id}"
        session_data = await redis_client.get(session_key)

        if session_data:
            import json
            data = json.loads(session_data)
            logger.info(f"会话恢复: session_id={session_id}, user_id={user_id}")

            # 续期 TTL
            await redis_client.expire(session_key, 3600)

            state["current_node"] = "session_check"
            state["node_results"]["session_check"] = {
                "status": "restored",
                "session_id": session_id,
                "created_at": data.get("created_at"),
            }
            return state

    # 创建新会话
    new_session_id = f"sess_{uuid.uuid4().hex[:16]}"
    session_key = f"session:{tenant_id}:{new_session_id}"

    session_data = {
        "session_id": new_session_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "created_at": datetime.now().isoformat(),
        "last_active_at": datetime.now().isoformat(),
    }

    await redis_client.setex(
        session_key,
        3600,
        json.dumps(session_data, ensure_ascii=False),
    )

    state["session_id"] = new_session_id
    state["current_node"] = "session_check"
    state["node_results"]["session_check"] = {
        "status": "created",
        "session_id": new_session_id,
        "created_at": session_data["created_at"],
    }

    logger.info(f"会话创建: session_id={new_session_id}, user_id={user_id}")
    return state
```

**输入/输出矩阵:**

| 输入字段 | 来源 | 输出字段 | 变更 |
|---------|------|---------|------|
| session_id | 用户请求 | session_id | 如为空则创建新 ID |
| tenant_id | 用户请求 | tenant_id | 不变 |
| user_id | 用户请求 | user_id | 不变 |
| current_node | State | current_node | 设置为 "session_check" |
| node_results | State | node_results | 记录 session 操作结果 |

---

### 5.2 Login Check Node

**功能:** 验证 JWT Token 有效性

**职责:**
- 从请求上下文获取 JWT Token
- 验证 Token 签名、有效期、类型
- 解析 Token Payload，提取 user_id / tenant_id
- 校验用户是否启用

```python
# backend/graph/main/login_node.py

from typing import Dict, Any
from loguru import logger
from backend.graph.state.main_graph_state import MainGraphState
from backend.graph.exceptions import GraphErrorCode
from backend.core.security import decode_access_token


async def login_check_node(
    state: MainGraphState,
    jwt_token: str,
) -> MainGraphState:
    """Login 校验节点

    校验逻辑:
    1. 解析 JWT Access Token
    2. 验证 Token 类型为 "access"
    3. 提取 user_id, tenant_id
    4. 校验通过 → 继续执行
    5. 校验失败 → 设置 error_code

    Args:
        state: Main Graph State
        jwt_token: 从 API 层传入的 JWT Bearer Token
    """
    state["current_node"] = "login_check"

    try:
        if not jwt_token or not jwt_token.startswith("Bearer "):
            logger.warning("JWT Token 格式错误")
            state["error_code"] = GraphErrorCode.SESSION_INVALID
            state["error_message"] = "认证令牌格式错误"
            state["node_results"]["login_check"] = {
                "status": "failed",
                "reason": "token_format_error",
            }
            return state

        token = jwt_token.replace("Bearer ", "")
        payload = decode_access_token(token)

        if payload is None:
            logger.warning("JWT Token 无效或已过期")
            state["error_code"] = GraphErrorCode.SESSION_EXPIRED
            state["error_message"] = "认证令牌无效或已过期，请重新登录"
            state["node_results"]["login_check"] = {
                "status": "failed",
                "reason": "token_invalid_or_expired",
            }
            return state

        # Token 有效，提取用户信息
        user_id = str(payload.get("user_id", ""))
        tenant_id = str(payload.get("tenant_id", "default"))

        if not user_id:
            state["error_code"] = GraphErrorCode.SESSION_INVALID
            state["error_message"] = "Token 中缺少用户标识"
            state["node_results"]["login_check"] = {
                "status": "failed",
                "reason": "user_id_missing",
            }
            return state

        state["user_id"] = user_id
        state["tenant_id"] = tenant_id
        state["node_results"]["login_check"] = {
            "status": "success",
            "user_id": user_id,
            "tenant_id": tenant_id,
        }

        logger.info(f"登录验证通过: user_id={user_id}, tenant_id={tenant_id}")
        return state

    except Exception as e:
        logger.error(f"登录验证异常: {e}")
        state["error_code"] = GraphErrorCode.SESSION_INVALID
        state["error_message"] = f"认证异常: {str(e)}"
        state["node_results"]["login_check"] = {
            "status": "failed",
            "reason": "unexpected_error",
        }
        return state
```

**输入/输出矩阵:**

| 输入 | 来源 | 输出 | 变更 |
|------|------|------|------|
| jwt_token | API 层传入 | user_id | 从 Token Payload 提取 |
| - | - | tenant_id | 从 Token Payload 提取 |
| - | - | current_node | 设置为 "login_check" |
| - | - | error_code | 失败时设置 |

---

### 5.3 Intent Router Node

**功能:** 基于 LLM 分析用户输入意图，路由到对应 Sub Graph

**职责:**
- 从 state.messages 获取用户最新输入
- 调用 LLM 进行意图分类
- 返回 intent + intent_confidence
- 基于意图进行条件路由

```python
# backend/graph/main/intent_router_node.py

from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from loguru import logger
from backend.graph.state.main_graph_state import MainGraphState
from backend.graph.exceptions import GraphErrorCode
from backend.settings import settings
from backend.graph.retry.retry_handler import retry_with_backoff
import json


INTENT_CLASSIFICATION_PROMPT = """你是采购智能平台的意图分析器。根据用户的输入，将意图分类为以下类别之一。

## 意图分类

| 类别 | 关键词 | 典型场景 |
|------|--------|----------|
| requirement | 需求、采购、规格、数量、预算、申请 | 用户需要澄清或明确采购需求 |
| supplier | 供应商、报价、评估、比价、资质、评分 | 用户需要评估或比较供应商 |
| contract | 合同、订单、发票、匹配、比对、差异、三单 | 用户需要比对合同/订单/发票 |
| qa | 什么是、如何、流程、政策、规范、问题 | 用户询问采购相关知识或流程 |
| unknown | 无法判断 | 无法识别意图 |

## 输出格式

严格按以下 JSON 格式输出，不要包含任何其他内容:

```json
{
    "intent": "requirement",
    "confidence": 0.95,
    "reason": "用户描述了采购需求的具体规格"
}
```

## 分类规则

1. 如果用户输入包含多个意图，选择最匹配的一个
2. 如果所有类别的匹配度都低于 0.6，分类为 "unknown"
3. 注意区分 requirement（需求澄清）和 qa（知识问答）:
   - requirement: 用户有明确的采购需求需要处理
   - qa: 用户询问采购知识、流程、政策等

## 示例

用户: "我们需要采购500台联想笔记本电脑，预算50万以内"
输出: {"intent": "requirement", "confidence": 0.95, "reason": "用户描述了明确的采购需求"}

用户: "对比一下华为和思科的报价"
输出: {"intent": "supplier", "confidence": 0.90, "reason": "用户需要供应商报价对比"}

用户: "帮我核对一下这份合同和发票是否一致"
输出: {"intent": "contract", "confidence": 0.92, "reason": "用户需要进行合同与发票比对"}

用户: "采购流程是什么样的"
输出: {"intent": "qa", "confidence": 0.88, "reason": "用户询问采购流程知识"}

用户: "你好"
输出: {"intent": "unknown", "confidence": 0.30, "reason": "无法从问候语中判断采购意图"}
"""


async def intent_router_node(
    state: MainGraphState,
    llm: ChatOpenAI,
) -> MainGraphState:
    """意图路由节点

    使用 LLM 分析用户输入，输出意图分类结果。

    Args:
        state: Main Graph State
        llm: DeepSeek ChatOpenAI 实例
    """
    state["current_node"] = "intent_router"

    try:
        messages = state.get("messages", [])
        if not messages:
            state["intent"] = "unknown"
            state["intent_confidence"] = 0.0
            state["node_results"]["intent_router"] = {
                "status": "failed",
                "reason": "no_messages",
            }
            return state

        # 获取用户最新输入
        user_input = ""
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                user_input = msg.content
                break

        if not user_input:
            state["intent"] = "unknown"
            state["intent_confidence"] = 0.0
            return state

        # 调用 LLM 进行意图分类
        llm_response = await retry_with_backoff(
            llm.ainvoke,
            [
                SystemMessage(content=INTENT_CLASSIFICATION_PROMPT),
                HumanMessage(content=f"用户输入: {user_input}"),
            ],
            max_retries=state.get("max_retries", 3),
            retry_count=state.get("retry_count", 0),
        )

        # 解析 LLM 返回的 JSON
        content = llm_response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        result = json.loads(content)
        intent = result.get("intent", "unknown")
        confidence = result.get("confidence", 0.0)
        reason = result.get("reason", "")

        # 置信度校验
        MIN_CONFIDENCE = 0.6
        if confidence < MIN_CONFIDENCE:
            intent = "unknown"
            logger.warning(
                f"意图置信度过低: intent={intent}, confidence={confidence}"
            )

        state["intent"] = intent
        state["intent_confidence"] = confidence
        state["node_results"]["intent_router"] = {
            "status": "success",
            "intent": intent,
            "confidence": confidence,
            "reason": reason,
        }

        logger.info(f"意图分类: intent={intent}, confidence={confidence:.2f}")
        return state

    except json.JSONDecodeError as e:
        logger.error(f"意图分类 JSON 解析失败: {e}")
        state["intent"] = "unknown"
        state["intent_confidence"] = 0.0
        state["node_results"]["intent_router"] = {
            "status": "failed",
            "reason": "json_parse_error",
        }
        return state

    except Exception as e:
        logger.error(f"意图分类异常: {e}")
        state["error_code"] = GraphErrorCode.INTENT_UNKNOWN
        state["error_message"] = f"意图分类失败: {str(e)}"
        state["intent"] = "unknown"
        state["intent_confidence"] = 0.0
        state["node_results"]["intent_router"] = {
            "status": "failed",
            "reason": str(e),
        }
        return state
```

**条件路由实现:**

```python
@staticmethod
def _route_intent(state: MainGraphState) -> str:
    """根据意图路由到对应 Sub Graph"""
    intent = state.get("intent", "")
    route_map = {
        "requirement": "requirement_graph",
        "supplier": "supplier_graph",
        "contract": "contract_graph",
        "qa": "purchase_qa_graph",
        "unknown": "stream_output",  # 直接进入流式输出，提示用户
    }
    return route_map.get(intent, "stream_output")
```

---

### 5.4 Stream Output Node

**功能:** 汇总 Sub Graph 输出并触发最终 SSE 流式事件

**职责:**
- 从 state.stream_buffer 和 state.stream_output 读取内容
- 通过 `on_chain_stream` 事件将结果发送给 API 层
- 记录输出完整性

```python
# backend/graph/main/stream_node.py

from typing import Dict, Any
from loguru import logger
from backend.graph.state.main_graph_state import MainGraphState


async def stream_output_node(state: MainGraphState) -> MainGraphState:
    """流式输出节点

    汇总流式输出结果:
    1. 从 stream_buffer 获取碎片 Token
    2. 拼接为完整输出，写入 stream_output
    3. 从 messages 获取 LLM 最终回复
    4. 准备最终 SSE done 事件

    此节点的输出通过 GraphManager.stream() 转换为 SSE 事件。
    """
    state["current_node"] = "stream_output"

    # 从 messages 获取最新的 AIMessage（LLM 回复）
    messages = state.get("messages", [])
    last_ai_message = ""
    for msg in reversed(messages):
        if hasattr(msg, "type") and msg.type == "ai":
            last_ai_message = msg.content
            break

    # 如果 Sub Graph 设置了 stream_output，优先使用
    if not state.get("stream_output"):
        state["stream_output"] = last_ai_message

    # 合并流式缓冲区
    stream_buffer = state.get("stream_buffer", [])
    if stream_buffer and not state["stream_output"]:
        state["stream_output"] = "".join(stream_buffer)

    state["node_results"]["stream_output"] = {
        "status": "success",
        "output_length": len(state["stream_output"]),
    }

    logger.info(
        f"流式输出完成: output_length={len(state['stream_output'])}, "
        f"session_id={state.get('session_id')}"
    )
    return state
```

---

### 5.5 Checkpoint Save Node

**功能:** 保存 Graph 执行状态快照

**职责:**
- LangGraph 框架自动在每个 Node 执行后保存 Checkpoint
- 此节点是显式确认点,确保最终状态已持久化
- 生成 checkpoint_id 供断点续传使用

```python
# backend/graph/main/checkpoint_node.py

from typing import Dict, Any
from datetime import datetime
import uuid
from loguru import logger
from backend.graph.state.main_graph_state import MainGraphState


async def checkpoint_save_node(state: MainGraphState) -> MainGraphState:
    """Checkpoint 保存节点

    确认 Checkpoint 已持久化:
    1. 生成唯一 checkpoint_id
    2. 标记 last_node
    3. 记录保存时间

    Note: LangGraph 框架在每个 Node 执行完成后自动保存 Checkpoint。
    此节点是框架自动保存逻辑的补充，用于标记最终状态的完整性。
    """
    state["current_node"] = "checkpoint_save"

    checkpoint_id = f"ckpt_{uuid.uuid4().hex[:12]}"
    state["checkpoint_id"] = checkpoint_id
    state["last_node"] = "checkpoint_save"

    state["node_results"]["checkpoint_save"] = {
        "status": "success",
        "checkpoint_id": checkpoint_id,
        "saved_at": datetime.now().isoformat(),
        "last_node": "checkpoint_save",
    }

    logger.debug(
        f"Checkpoint 保存: checkpoint_id={checkpoint_id}, "
        f"session_id={state.get('session_id')}"
    )
    return state
```

---

### 5.6 Memory Manager Node

**功能:** 管理跨轮次对话记忆

**职责:**
- 将当前轮次的对话追加到记忆上下文
- 滑动窗口裁剪（保留最近 10 轮）
- 触发对话摘要压缩（超过 20 轮时）
- 持久化到 Redis

```python
# backend/graph/main/memory_node.py

from typing import Dict, Any
from datetime import datetime
from loguru import logger
from backend.graph.state.main_graph_state import MainGraphState


async def memory_manager_node(
    state: MainGraphState,
    memory_manager: Any,  # GraphMemoryManager 实例
) -> MainGraphState:
    """Memory 管理节点

    对话记忆管理:
    1. 提取当前轮次的 user + assistant 消息
    2. 保存到 Redis
    3. 滑动窗口裁剪（保留最近 context_window_size 轮）
    4. 触发摘要压缩（超过 summary_trigger_rounds 轮）
    """
    state["current_node"] = "memory_manager"

    try:
        tenant_id = state.get("tenant_id", "default")
        user_id = state.get("user_id", "")
        session_id = state.get("session_id", "")

        if not all([user_id, session_id]):
            logger.warning("Memory 管理缺少必要参数，跳过")
            state["node_results"]["memory_manager"] = {
                "status": "skipped",
                "reason": "missing_user_or_session",
            }
            return state

        # 提取当前轮次消息
        messages = state.get("messages", [])
        current_round = []

        for msg in messages:
            if hasattr(msg, "content"):
                current_round.append({
                    "role": msg.type,
                    "content": msg.content,
                    "timestamp": datetime.now().isoformat(),
                })

        # 保存到记忆管理器
        await memory_manager.save_context(
            tenant_id=tenant_id,
            user_id=user_id,
            session_id=session_id,
            messages=current_round,
        )

        # 获取更新后的记忆上下文
        context = await memory_manager.get_context(
            tenant_id=tenant_id,
            user_id=user_id,
            session_id=session_id,
        )
        state["memory_context"] = context

        state["node_results"]["memory_manager"] = {
            "status": "success",
            "round_count": context.get("round_count", 0),
            "messages_saved": len(current_round),
        }

        logger.info(
            f"Memory 更新: session_id={session_id}, "
            f"rounds={context.get('round_count', 0)}"
        )
        return state

    except Exception as e:
        logger.error(f"Memory 管理异常: {e}")
        state["node_results"]["memory_manager"] = {
            "status": "failed",
            "reason": str(e),
        }
        return state
```

---

## 6. Edge 与条件路由

### 6.1 固定边

| 源节点 | 目标节点 | 说明 |
|--------|---------|------|
| entry_point | session_check | Graph 入口 |
| session_check | login_check | 会话校验后进入登录验证 |
| login_check | intent_router | 登录验证后进入意图路由 |
| requirement_graph | stream_output | 需求澄清完成后流式输出 |
| supplier_graph | stream_output | 供应商评估完成后流式输出 |
| contract_graph | stream_output | 三单匹配完成后流式输出 |
| purchase_qa_graph | stream_output | 智能问答完成后流式输出 |
| stream_output | checkpoint_save | 流式输出后保存 Checkpoint |
| checkpoint_save | memory_manager | Checkpoint 后更新记忆 |
| memory_manager | END | Graph 执行结束 |

### 6.2 条件边

| 条件 | 源节点 | 条件逻辑 | 匹配结果 | 目标节点 |
|------|--------|---------|---------|---------|
| 意图路由 | intent_router | intent == "requirement" | requirement | requirement_graph |
| 意图路由 | intent_router | intent == "supplier" | supplier | supplier_graph |
| 意图路由 | intent_router | intent == "contract" | contract | contract_graph |
| 意图路由 | intent_router | intent == "qa" | qa | purchase_qa_graph |
| 意图路由 | intent_router | intent == "unknown" | unknown | stream_output |
| 意图路由 | intent_router | 其他（兜底） | unknown | stream_output |

### 6.3 Graph 构建代码

```python
# backend/graph/main/main_graph_builder.py (片段)

def build_main_graph(
    checkpointer: Any,
    store: Any,
    redis_client: Any,
    llm: ChatOpenAI,
    memory_manager: Any,
    jwt_token: str,
) -> StateGraph:
    """构建 Main Graph"""
    from backend.graph.main.session_node import session_check_node
    from backend.graph.main.login_node import login_check_node
    from backend.graph.main.intent_router_node import intent_router_node
    from backend.graph.main.stream_node import stream_output_node
    from backend.graph.main.checkpoint_node import checkpoint_save_node
    from backend.graph.main.memory_node import memory_manager_node

    workflow = StateGraph(MainGraphState)

    # 添加 Main Graph 6 个节点
    workflow.add_node(
        "session_check",
        lambda state: session_check_node(state, redis_client),
    )
    workflow.add_node(
        "login_check",
        lambda state: login_check_node(state, jwt_token),
    )
    workflow.add_node(
        "intent_router",
        lambda state: intent_router_node(state, llm),
    )
    workflow.add_node("stream_output", stream_output_node)
    workflow.add_node("checkpoint_save", checkpoint_save_node)
    workflow.add_node(
        "memory_manager",
        lambda state: memory_manager_node(state, memory_manager),
    )

    # 添加 Sub Graph
    from backend.graph.sub.requirement_graph import build_requirement_graph
    from backend.graph.sub.supplier_graph import build_supplier_graph
    from backend.graph.sub.contract_graph import build_contract_graph
    from backend.graph.sub.purchase_qa_graph import build_purchase_qa_graph

    workflow.add_node("requirement_graph", build_requirement_graph())
    workflow.add_node("supplier_graph", build_supplier_graph())
    workflow.add_node("contract_graph", build_contract_graph())
    workflow.add_node("purchase_qa_graph", build_purchase_qa_graph())

    # 入口
    workflow.set_entry_point("session_check")

    # 固定边
    workflow.add_edge("session_check", "login_check")
    workflow.add_edge("login_check", "intent_router")

    # 条件路由
    workflow.add_conditional_edges(
        "intent_router",
        _route_intent,
        {
            "requirement": "requirement_graph",
            "supplier": "supplier_graph",
            "contract": "contract_graph",
            "qa": "purchase_qa_graph",
            "unknown": "stream_output",
        },
    )

    # Sub Graph → Stream
    workflow.add_edge("requirement_graph", "stream_output")
    workflow.add_edge("supplier_graph", "stream_output")
    workflow.add_edge("contract_graph", "stream_output")
    workflow.add_edge("purchase_qa_graph", "stream_output")

    # Stream → Checkpoint → Memory → END
    workflow.add_edge("stream_output", "checkpoint_save")
    workflow.add_edge("checkpoint_save", "memory_manager")
    workflow.add_edge("memory_manager", END)

    return workflow.compile(checkpointer=checkpointer, store=store)
```

---

## 7. DTO 定义

```python
# backend/dto/chat.py

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ChatStreamRequest(BaseModel):
    """对话流式请求"""
    message: str = Field(..., min_length=1, max_length=5000, description="用户输入")
    session_id: str = Field(default="", description="会话 ID，为空则创建新会话")
    attachments: Optional[List[str]] = Field(
        default=None, description="附件文件 URL 列表"
    )


class ChatHistoryRequest(BaseModel):
    """对话历史请求"""
    session_id: str = Field(..., description="会话 ID")
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=50, description="每页条数")


class ChatSessionInfo(BaseModel):
    """会话信息"""
    session_id: str = Field(description="会话 ID")
    title: str = Field(description="会话标题")
    message_count: int = Field(description="消息数量")
    created_at: str = Field(description="创建时间")
    last_active_at: str = Field(description="最后活跃时间")


class ChatSessionListResponse(BaseModel):
    """会话列表响应"""
    total: int = Field(description="总会话数")
    sessions: List[ChatSessionInfo] = Field(description="会话列表")


class ChatDeleteRequest(BaseModel):
    """删除对话请求"""
    session_id: str = Field(..., description="会话 ID")
```

---

## 8. Prompt 模板

### 8.1 Intent Router Prompt

文件: `backend/prompt/intent_router.txt`

```
你是采购智能平台的意图分析器。根据用户的输入，将意图分类为以下类别之一。

## 意图分类

| 类别 | 关键词 | 典型场景 |
|------|--------|----------|
| requirement | 需求、采购、规格、数量、预算、申请 | 用户需要澄清或明确采购需求 |
| supplier | 供应商、报价、评估、比价、资质、评分 | 用户需要评估或比较供应商 |
| contract | 合同、订单、发票、匹配、比对、差异、三单 | 用户需要比对合同/订单/发票 |
| qa | 什么是、如何、流程、政策、规范、问题 | 用户询问采购相关知识或流程 |
| unknown | 无法判断 | 无法识别意图 |

## 输出格式

严格按以下 JSON 格式输出，不要包含任何其他内容:

{"intent": "requirement", "confidence": 0.95, "reason": "用户描述了采购需求的具体规格"}

## 分类规则

1. 如果用户输入包含多个意图，选择最匹配的一个
2. 如果所有类别的匹配度都低于 0.6，分类为 "unknown"
3. 注意区分 requirement（需求澄清）和 qa（知识问答）
```

### 8.2 Unknown Intent Prompt

文件: `backend/prompt/unknown_intent.txt`

```
你是采购智能平台的助手。用户当前输入无法被明确分类为采购相关意图。
请友好地引导用户提供更多信息，帮助用户明确其采购相关需求。

你可以提示用户:
1. "您可以描述需要采购的物品规格、数量和预算"
2. "您可以提供供应商名称，我来帮您评估"
3. "您可以上传合同和发票，我来帮您比对"
4. "您可以询问采购流程、政策等相关问题"
```

### 8.3 System Prompt

文件: `backend/prompt/system_prompt.txt`

```
你是采购智能 AI 助手的核心调度器。你负责:
1. 维护对话会话
2. 验证用户身份
3. 识别用户意图
4. 将请求路由到对应的专业处理模块

你不直接回答业务问题，而是确保请求被正确处理。
```

---

## 9. MCP 调用

Main Graph 不直接调用任何 MCP Tool。

Main Graph 通过以下方式与 MCP 交互：
- **Sub Graph 代理**: 所有 MCP 调用由 Sub Graph 的 context_prepare 节点发起
- **MCP Gateway**: Sub Graph 通过统一的 MCPGateway 调用 MCP Tool
- **结果汇总**: Sub Graph 将 MCP 调用结果写入 state.mcp_results

---

## 10. 异常处理

| 场景 | 错误码 | 处理方式 |
|------|--------|---------|
| session_id 无效 | 4001 | 返回错误，前端引导用户刷新 |
| JWT Token 过期 | 4002 | 返回错误，前端触发 refresh_token |
| 意图置信度 < 0.6 | 4010 | 视为 unknown，引导用户明确意图 |
| LLM 调用超时 | 4020 | 重试 3 次 → 返回服务不可用提示 |
| Sub Graph 返回错误 | 4050 | 读取 state.error_message 并透传 |
| State 缺少必要字段 | 4040 | 返回内部错误，记录日志 |

### 不确定性处理

| 场景 | 处理策略 |
|------|---------|
| intent == "unknown" | 直接进入 stream_output，用友好文案提示用户明确意图 |
| intent_confidence 在 0.5-0.6 | 加入 user context 二次分析（如历史对话偏好） |
| 多轮对话歧义 | 优先使用上下文中的意图延续 |

---

## 11. 性能要求

| 指标 | 目标值 | 测量方式 |
|------|--------|---------|
| Session 校验延迟 | < 50ms | Redis GET 耗时 |
| Login 校验延迟 | < 10ms | JWT decode 耗时 |
| Intent Router 延迟 | < 1000ms | LLM API 调用耗时 |
| Checkpoint 持久化延迟 | < 50ms | Redis SET 耗时 |
| Memory 保存延迟 | < 100ms | Redis SET 耗时 |
| Main Graph 总延迟（不含 Sub Graph） | < 1500ms | 从 entry 到 END |

---

## 12. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 Main Graph 设计 |
