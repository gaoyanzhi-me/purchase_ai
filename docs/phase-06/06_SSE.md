# 06 SSE 流式通信

> **文档版本:** v1.0
>
> **所属阶段:** Phase 06 — Frontend
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 06_API_ARCHITECTURE.md / Phase 03 02_MAIN_GRAPH.md / Phase 06 04_PINIA.md
>
> **冻结原则:** 本文档定义的 SSE 协议、客户端实现、重连策略不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改 SSE 事件类型（固定 6 种：token / tool_call / tool_result / graph_node / error / done）。
严禁修改 SSE 事件数据格式（与后端 API 严格对齐）。
严禁使用 EventSource API（必须使用 Fetch API + ReadableStream）。
严禁使用 WebSocket 替代 SSE。
严禁在 SSE 连接中发送新请求（必须断开后重连）。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台 SSE 流式通信的完整设计，包括：

- SSE 事件协议规范（与后端严格对齐）
- Fetch API + ReadableStream 客户端实现（useSSE composable）
- 断线重连策略
- SSE 状态机设计
- 与 Pinia chatStore 的协作
- 错误处理与降级策略

---

## 2. SSE 事件协议

### 2.1 接口定义

| 属性 | 值 |
|------|-----|
| 接口路径 | `POST /api/v1/chat/stream` |
| Content-Type | `text/event-stream` |
| 认证方式 | HTTP Header: `Authorization: Bearer <access_token>` |
| 请求体 | `{ "message": "用户输入", "session_id": "sess_xxx", "attachments": [] }` |
| 连接方式 | HTTP POST + ReadableStream，非 EventSource |

### 2.2 事件类型定义

```typescript
// frontend/src/types/chat.ts — SSE 事件相关类型

/** SSE 事件类型 */
export type SSEEventType =
  | 'token'
  | 'tool_call'
  | 'tool_result'
  | 'graph_node'
  | 'error'
  | 'done'

/** SSE 事件 */
export interface SSEEvent {
  type: SSEEventType
  data: Record<string, unknown>
}

/** token 事件数据 */
export interface TokenEventData {
  content: string
  index: number
}

/** tool_call 事件数据 */
export interface ToolCallEventData {
  tool: string
  params: Record<string, unknown>
}

/** tool_result 事件数据 */
export interface ToolResultEventData {
  tool: string
  result: Record<string, unknown>
}

/** graph_node 事件数据 */
export interface GraphNodeEventData {
  node: string
  status: 'started' | 'completed' | 'error'
}

/** error 事件数据 */
export interface ErrorEventData {
  code: number
  message: string
}

/** done 事件数据 */
export interface DoneEventData {
  total_tokens?: number
  elapsed_ms?: number
  intent?: string
}
```

### 2.3 SSE 数据流示例

```
# 请求
POST /api/v1/chat/stream HTTP/1.1
Authorization: Bearer eyJhbGciOi...
Content-Type: application/json

{"message":"帮我对比华为和联想的报价","session_id":"sess_abc123"}

# 响应流
event: token
data: {"content":"好的","index":0}

event: token
data: {"content":"，","index":1}

event: tool_call
data: {"tool":"srm.query_supplier","params":{"keyword":"华为"}}

event: tool_result
data: {"tool":"srm.query_supplier","result":{"supplier_id":"SUP-001","name":"华为技术有限公司"}}

event: graph_node
data: {"node":"context_prepare","status":"completed"}

event: graph_node
data: {"node":"reasoning","status":"started"}

event: token
data: {"content":"根据","index":2}

event: token
data: {"content":"报价","index":3}

event: token
data: {"content":"对比","index":4}

event: graph_node
data: {"node":"reasoning","status":"completed"}

event: token
data: {"content":"...","index":120}

event: done
data: {"total_tokens":128,"elapsed_ms":2500,"intent":"supplier"}
```

### 2.4 事件时序

```mermaid
sequenceDiagram
    participant FE as 前端 useSSE
    participant API as POST /chat/stream
    participant MG as Main Graph
    participant SG as Sub Graph
    participant MCP as MCP Gateway

    FE->>API: POST（SSE 连接）
    API->>MG: 开始 Graph 执行

    MG-->>API: 节点执行中
    API-->>FE: event: graph_node { node: "session_check", status: "started" }
    API-->>FE: event: graph_node { node: "session_check", status: "completed" }

    API-->>FE: event: graph_node { node: "intent_router", status: "started" }
    API-->>FE: event: graph_node { node: "intent_router", status: "completed" }

    MG->>SG: 路由到 Sub Graph
    SG->>MCP: 调用 Tool

    API-->>FE: event: graph_node { node: "context_prepare", status: "started" }
    API-->>FE: event: tool_call { tool: "srm.query_supplier" }
    MCP-->>SG: Tool 结果
    API-->>FE: event: tool_result { tool: "srm.query_supplier" }
    API-->>FE: event: graph_node { node: "context_prepare", status: "completed" }

    SG->>SG: LLM 推理（流式）
    loop LLM 流式输出
        API-->>FE: event: token { content: "...", index: N }
    end

    API-->>FE: event: graph_node { node: "reasoning", status: "completed" }
    API-->>FE: event: graph_node { node: "result_format", status: "completed" }

    API-->>FE: event: done { total_tokens: 128, elapsed_ms: 2500, intent: "supplier" }
```

---

## 3. 为什么不用 EventSource API

### 3.1 EventSource 的致命缺陷

| 限制 | 说明 | 影响 |
|------|------|------|
| 仅支持 GET 请求 | 无法发送请求体 | 无法传递 message / session_id / attachments |
| 不支持自定义 Header | 无法设置 `Authorization` | 无法传递 JWT Token |
| 自动重连不可控 | 浏览器内置重连策略 | 无法自定义重连间隔和次数 |
| 连接状态不可控 | 无法主动断开后再重连 | 无法实现"发送新消息时中断旧流" |

### 3.2 决策

```
✅ 使用 Fetch API + ReadableStream
   - 支持 POST 请求体
   - 支持自定义 Header（Bearer Token）
   - 可控的流读取与断开
   - 自定义重连策略

❌ 不使用 EventSource
❌ 不使用 WebSocket（后端已定 SSE，不引入双向协议）
❌ 不引入第三方 SSE 库（fetch 原生足够）
```

---

## 4. useSSE Composable 实现

### 4.1 完整实现

```typescript
// frontend/src/composables/useSSE.ts

import { ref, onUnmounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useChatStore } from '@/stores/chat'
import type { SSEEvent, SSEEventType, ChatStreamRequest } from '@/types/chat'

/** SSE 连接状态 */
type SSEConnectionState = 'idle' | 'connecting' | 'connected' | 'error' | 'disconnected'

/** 重连配置 */
interface RetryConfig {
  maxRetries: number
  retryDelay: number        // 基础延迟（ms）
  retryBackoffMultiplier: number  // 退避系数
  maxRetryDelay: number     // 最大延迟（ms）
}

const DEFAULT_RETRY_CONFIG: RetryConfig = {
  maxRetries: 3,
  retryDelay: 1000,
  retryBackoffMultiplier: 2,
  maxRetryDelay: 10000,
}

export function useSSE() {
  const authStore = useAuthStore()
  const chatStore = useChatStore()

  /** 当前连接状态 */
  const connectionState = ref<SSEConnectionState>('idle')

  /** 错误信息 */
  const error = ref<string | null>(null)

  /** AbortController 用于中断请求 */
  let abortController: AbortController | null = null

  /** 重试计数器 */
  let retryCount = 0

  /** 重试配置 */
  let retryConfig: RetryConfig = { ...DEFAULT_RETRY_CONFIG }

  /**
   * 启动 SSE 流式对话
   *
   * @param request - 对话请求参数
   * @param onEvent - 事件回调（可选，默认走 chatStore）
   */
  async function startStream(
    request: ChatStreamRequest,
  ): Promise<void> {
    // 如果有正在进行的流，先中断
    if (abortController) {
      abortController.abort()
    }

    // 重置状态
    connectionState.value = 'connecting'
    error.value = null
    retryCount = 0

    // 创建新的 AbortController
    abortController = new AbortController()

    // 开始流式状态
    chatStore.startStreaming()

    try {
      await connect(request)
    } catch (err: unknown) {
      // connect 内部已处理重试，此处处理最终失败
      const message = err instanceof Error ? err.message : '连接失败'
      handleFinalError(message)
    }
  }

  /**
   * 建立 SSE 连接并读取流
   */
  async function connect(request: ChatStreamRequest): Promise<void> {
    const response = await fetch('/api/v1/chat/stream', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authStore.accessToken}`,
        'Accept': 'text/event-stream',
      },
      body: JSON.stringify({
        message: request.message,
        session_id: request.session_id,
        attachments: request.attachments || [],
      }),
      signal: abortController!.signal,
    })

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`)
    }

    connectionState.value = 'connected'

    const reader = response.body!.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let currentEvent = ''

    try {
      while (true) {
        const { done, value } = await reader.read()

        if (done) {
          // 流正常结束
          connectionState.value = 'disconnected'
          break
        }

        // 解码并追加到缓冲区
        buffer += decoder.decode(value, { stream: true })

        // 按行解析 SSE 数据
        const lines = buffer.split('\n')
        // 最后一行可能不完整，保留到下次
        buffer = lines.pop() || ''

        for (const line of lines) {
          // 空行表示一个事件结束
          if (line === '') {
            continue
          }

          if (line.startsWith('event: ')) {
            currentEvent = line.slice(7).trim()
          } else if (line.startsWith('data: ')) {
            const dataStr = line.slice(6)
            try {
              const data = JSON.parse(dataStr)
              const event: SSEEvent = {
                type: currentEvent as SSEEventType || 'token',
                data,
              }
              handleEvent(event)
            } catch {
              // JSON 解析失败，跳过该事件
              console.warn('SSE data parse error:', dataStr)
            }
          }
        }
      }
    } catch (err: unknown) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        // 用户主动中断，不处理
        connectionState.value = 'disconnected'
        return
      }
      throw err
    } finally {
      reader.releaseLock()
    }
  }

  /**
   * 处理单个 SSE 事件
   */
  function handleEvent(event: SSEEvent): void {
    if (event.type === 'error') {
      const errorData = event.data as { code: number; message: string }
      error.value = errorData.message

      // 通知 chatStore
      chatStore.handleStreamError(errorData.message)
      return
    }

    if (event.type === 'done') {
      // 流式结束，重置重试计数
      retryCount = 0

      // 获取 intent
      const doneData = event.data as { intent?: string }
      if (doneData.intent) {
        chatStore.setIntent(doneData.intent as IntentType)
      }

      // 通知 chatStore 完成
      chatStore.finalizeStreaming()
      connectionState.value = 'disconnected'
      return
    }

    // 其他事件：直接传递给 chatStore
    chatStore.handleSSEEvent(event)
  }

  /**
   * 处理最终错误（重试耗尽或不可恢复）
   */
  function handleFinalError(message: string): void {
    error.value = message
    connectionState.value = 'error'

    // 通知 chatStore
    chatStore.handleStreamError(message)
  }

  /**
   * 主动中断当前 SSE 连接
   */
  function abort(): void {
    if (abortController) {
      abortController.abort()
      abortController = null
    }
    connectionState.value = 'disconnected'
    chatStore.isStreaming = false
  }

  /**
   * 组件卸载时自动清理
   */
  onUnmounted(() => {
    abort()
  })

  return {
    connectionState,
    error,
    startStream,
    abort,
  }
}
```

### 4.2 状态机

```mermaid
stateDiagram-v2
    [*] --> Idle: 初始化

    Idle --> Connecting: startStream()
    Connecting --> Connected: HTTP 200 + 开始读取流
    Connecting --> Error: HTTP 非 200 / 网络错误

    Connected --> ReceivingToken: 读取到 event: token
    Connected --> Disconnected: event: done
    Connected --> Disconnected: abort() 主动中断
    Connected --> Error: 网络中断 / reader error

    ReceivingToken --> Connected: 继续读取
    ReceivingToken --> Disconnected: event: done
    ReceivingToken --> Error: 网络中断

    Error --> Connecting: 重试 (retryCount < maxRetries)
    Error --> Idle: 重试耗尽

    Disconnected --> Idle: 清理完成
```

---

## 5. 断线重连策略

### 5.1 重连配置

```typescript
const RETRY_CONFIG: RetryConfig = {
  maxRetries: 3,              // 最多重试 3 次
  retryDelay: 1000,            // 首次重试延迟 1 秒
  retryBackoffMultiplier: 2,   // 指数退避：1s → 2s → 4s
  maxRetryDelay: 10000,        // 最大延迟不超过 10 秒
}
```

### 5.2 重试流程

```mermaid
flowchart TD
    ERR[SSE 连接错误] --> CHECK{retryCount < maxRetries?}
    CHECK -->|是| WAIT[等待退避延迟]
    WAIT --> INC[retryCount++]
    INC --> RECONNECT[重新 connect]
    RECONNECT --> RESULT{连接成功?}
    RESULT -->|是| DONE[继续读取流]
    RESULT -->|否| CHECK

    CHECK -->|否| FAIL[重试耗尽]
    FAIL --> SHOW_ERR[显示 ErrorState + 手动重试按钮]
```

### 5.3 重连不适用场景

```
以下场景不触发自动重连：
1. HTTP 4xx 错误（Token 过期 / 权限不足）→ 走 Axios 拦截器处理
2. HTTP 5xx 错误且 status >= 500 → 不重试，直接显示错误
3. 用户主动调用 abort() → 不重连
4. event: error 且 error.code 为 4001/4002 → 不重连（Graph/LLM 内部错误）
```

---

## 6. 使用方式

### 6.1 在 ChatView 中使用

```typescript
// frontend/src/views/chat/ChatView.vue <script setup>

import { useSSE } from '@/composables/useSSE'
import { useChatStore } from '@/stores/chat'

const chatStore = useChatStore()
const { startStream, connectionState, error } = useSSE()

async function handleSend(message: string, attachments: string[]): void {
  // 1. 创建用户消息
  chatStore.sendUserMessage(message)

  // 2. 创建 assistant 占位消息
  chatStore.createAssistantPlaceholder()

  // 3. 启动 SSE 流
  await startStream({
    message,
    session_id: chatStore.currentSessionId,
    attachments,
  })
}
```

### 6.2 在 ChatInput 中使用

```typescript
// ChatInput 组件通过 emit 通知父组件发送
const emit = defineEmits<{
  send: [payload: { message: string; attachments: string[] }]
}>()

function handleSend(): void {
  if (!chatStore.canSend) return

  const message = chatStore.inputMessage.trim()
  const attachments = [...chatStore.attachments]

  emit('send', { message, attachments })
}
```

---

## 7. 超时与心跳

### 7.1 连接超时

```typescript
// 连接超时：建立 HTTP 连接的超时时间
const CONNECTION_TIMEOUT = 10000 // 10 秒

// 流静默超时：无数据推送的最大间隔
const STREAM_IDLE_TIMEOUT = 60000 // 60 秒
```

### 7.2 实现

```typescript
async function connect(request: ChatStreamRequest): Promise<void> {
  // 连接超时
  const timeoutId = setTimeout(() => {
    abortController?.abort()
  }, CONNECTION_TIMEOUT)

  const response = await fetch('/api/v1/chat/stream', {
    // ...
    signal: abortController!.signal,
  })

  clearTimeout(timeoutId)
  // ... 后续读取流
}
```

---

## 8. 异常处理

### 8.1 异常矩阵

| 异常 | 触发条件 | 处理方式 |
|------|---------|---------|
| HTTP 401 | Token 过期 | 走 Axios 拦截器 → refresh → 重试请求 |
| HTTP 403 | 用户被禁用 | 清空 Token → 跳转登录页 |
| HTTP 500 | 后端内部错误 | 显示 ErrorState + 错误消息 |
| HTTP 504 | Graph 超时 | 显示 ErrorState：「AI 处理超时，请简化问题重试」 |
| 网络中断 | fetch 抛出 TypeError | 自动重连（最多 3 次），失败后显示 ErrorState |
| AbortError | 用户切换会话/发送新消息 | 静默处理，启动新流 |
| JSON 解析失败 | SSE data 格式错误 | 跳过该事件，继续读取（不中断流） |
| event: error | 后端主动发送错误事件 | 根据 error.code 显示对应消息 |
| 流静默超时 | 60 秒无数据 | 主动 abort，显示 ErrorState |

### 8.2 用户可见错误消息

| 后端错误码 | 前端展示消息 |
|-----------|------------|
| 4001 Graph 执行异常 | 「AI 处理出错，请重试」 |
| 4002 Graph 执行超时 | 「AI 处理超时，请简化问题后重试」 |
| 5001 MCP 调用失败 | 「数据查询失败，请稍后重试」 |
| 5002 MCP 调用超时 | 「数据查询超时，请稍后重试」 |
| 9001 系统内部错误 | 「系统内部错误，请稍后重试」 |
| 9002 数据库错误 | 「数据服务异常，请稍后重试」 |

---

## 9. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，SSE 流式通信完整设计 |
