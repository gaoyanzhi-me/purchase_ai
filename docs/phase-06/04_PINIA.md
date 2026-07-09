# 04 Pinia 状态管理

> **文档版本:** v1.0
>
> **所属阶段:** Phase 06 — Frontend
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 06 01_FRONTEND_ARCHITECTURE.md / Phase 06 03_COMPONENT_DESIGN.md
>
> **冻结原则:** 本文档定义的 Store 数量（3 个）、State 结构、Actions 签名不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增 Pinia Store（固定 3 个：auth / chat / app）。
严禁修改 State 字段名称和类型。
严禁修改 Action 方法签名。
严禁在 Store 中直接操作 DOM。
严禁在 Store 中直接使用 fetch/axios（必须通过 api/ 层）。
严禁 Store 之间循环引用。
所有 Store 必须使用 Composition API 风格（defineStore + setup 函数）。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台的全部 Pinia Store 设计，包括：

- 3 个 Store 的完整定义
- State / Getters / Actions 完整签名
- Store 间依赖关系
- 持久化策略
- 数据流 Mermaid 图

---

## 2. Store 全景图

```
stores/
├── auth.ts    # 认证状态（Token / User / Login / Logout / Refresh）
├── chat.ts    # 对话状态（Messages / Streaming / Session / Intent）
└── app.ts     # 应用全局状态（Sidebar / Theme / Network）
```

### 2.1 Store 依赖关系

```mermaid
graph TD
    subgraph "View 层"
        Login["LoginView"]
        Chat["ChatView"]
    end

    subgraph "Store 层"
        Auth["useAuthStore<br/>认证状态"]
        ChatS["useChatStore<br/>对话状态"]
        AppS["useAppStore<br/>全局状态"]
    end

    subgraph "API 层"
        AuthAPI["auth.ts"]
        ChatAPI["chat.ts"]
        DocAPI["document.ts"]
        SupAPI["supplier.ts"]
    end

    Login --> Auth
    Chat --> Auth
    Chat --> ChatS
    Chat --> AppS

    Auth --> AuthAPI
    ChatS --> ChatAPI
    ChatS --> DocAPI
    ChatS --> SupAPI
    ChatS --> Auth

    AppS -.->|网络状态监听| ChatS
```

---

## 3. useAuthStore — 认证状态

### 3.1 State

```typescript
// frontend/src/stores/auth.ts

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { UserInfo, LoginRequest } from '@/types/auth'
import { loginApi, refreshTokenApi, logoutApi, getMeApi } from '@/api/auth'
import { router } from '@/router'

export const useAuthStore = defineStore('auth', () => {
  // ===== State =====

  /** Access Token */
  const accessToken = ref<string>(
    localStorage.getItem('access_token') || ''
  )

  /** Refresh Token */
  const refreshToken = ref<string>(
    localStorage.getItem('refresh_token') || ''
  )

  /** 当前用户信息 */
  const user = ref<UserInfo | null>(null)

  /** 是否正在加载用户信息 */
  const isLoadingUser = ref(false)
```

### 3.2 Getters

```typescript
  // ===== Getters =====

  /** 是否已登录 */
  const isLoggedIn = computed<boolean>(() => {
    return accessToken.value.length > 0
  })

  /** 用户名 */
  const username = computed<string>(() => {
    return user.value?.username || ''
  })

  /** 用户 ID */
  const userId = computed<number | null>(() => {
    return user.value?.user_id || null
  })
```

### 3.3 Actions

```typescript
  // ===== Actions =====

  /**
   * 设置 Token 并持久化到 localStorage
   */
  function setToken(access: string, refresh: string): void {
    accessToken.value = access
    refreshToken.value = refresh
    localStorage.setItem('access_token', access)
    localStorage.setItem('refresh_token', refresh)
  }

  /**
   * 设置用户信息
   */
  function setUser(userInfo: UserInfo): void {
    user.value = userInfo
  }

  /**
   * 清空认证状态
   */
  function clearAuth(): void {
    accessToken.value = ''
    refreshToken.value = ''
    user.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  }

  /**
   * 用户登录
   */
  async function login(credentials: LoginRequest): Promise<void> {
    const response = await loginApi(credentials)
    setToken(response.access_token, response.refresh_token)
    setUser({
      user_id: response.user_id,
      username: response.username,
      email: response.email,
      phone: null,
      avatar: response.avatar,
      is_active: true,
      last_login_at: null,
      created_at: '',
    })
  }

  /**
   * 用户登出
   */
  async function logout(): Promise<void> {
    try {
      await logoutApi()
    } finally {
      clearAuth()
      router.push('/login')
    }
  }

  /**
   * 尝试刷新 Token
   * @returns 刷新是否成功
   */
  async function tryRefresh(): Promise<boolean> {
    if (!refreshToken.value) {
      return false
    }
    try {
      const response = await refreshTokenApi(refreshToken.value)
      setToken(response.access_token, response.refresh_token)
      return true
    } catch {
      clearAuth()
      return false
    }
  }

  /**
   * 加载当前用户信息
   */
  async function fetchUserInfo(): Promise<void> {
    if (!isLoggedIn.value) return

    isLoadingUser.value = true
    try {
      const userInfo = await getMeApi()
      user.value = userInfo
    } catch {
      // 获取用户信息失败不清除 Token（可能网络问题）
      // 仅在上层调用时处理
    } finally {
      isLoadingUser.value = false
    }
  }

  return {
    // State
    accessToken,
    refreshToken,
    user,
    isLoadingUser,
    // Getters
    isLoggedIn,
    username,
    userId,
    // Actions
    setToken,
    setUser,
    clearAuth,
    login,
    logout,
    tryRefresh,
    fetchUserInfo,
  }
})
```

### 3.4 状态流转

```mermaid
stateDiagram-v2
    [*] --> Unauthenticated: 初始状态
    Unauthenticated --> Authenticating: login()
    Authenticating --> Authenticated: 登录成功
    Authenticating --> Unauthenticated: 登录失败

    Authenticated --> TokenExpiring: API 返回 401
    TokenExpiring --> Authenticated: refreshToken 成功
    TokenExpiring --> Unauthenticated: refreshToken 失败

    Authenticated --> Unauthenticated: logout()
    Authenticated --> Unauthenticated: Token 被清除

    note right of Authenticated: accessToken + refreshToken + user 均有效
    note right of Unauthenticated: 所有认证状态清空
```

---

## 4. useChatStore — 对话状态

### 4.1 State

```typescript
// frontend/src/stores/chat.ts

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type {
  ChatMessage,
  ChatSession,
  IntentType,
  SSEEvent,
  ToolCallInfo,
  GraphNodeInfo,
} from '@/types/chat'
import type { RequirementResult } from '@/types/requirement'
import type { SupplierEvaluation } from '@/types/supplier'
import type { MatchResult } from '@/types/threewaymatch'
import { v4 as uuidv4 } from 'uuid'

type BusinessData =
  | { type: 'requirement'; data: RequirementResult }
  | { type: 'supplier'; data: SupplierEvaluation[] }
  | { type: 'three_way_match'; data: MatchResult }

export const useChatStore = defineStore('chat', () => {
  // ===== State =====

  /** 当前会话 ID */
  const currentSessionId = ref<string>('')

  /** 会话列表 */
  const sessions = ref<ChatSession[]>([])

  /** 会话列表加载状态 */
  const isLoadingSessions = ref(false)

  /** 当前会话的消息列表 */
  const messages = ref<ChatMessage[]>([])

  /** 是否正在流式输出 */
  const isStreaming = ref(false)

  /** 流式文本内容（正在接收中） */
  const streamingContent = ref('')

  /** 当前对话意图 */
  const currentIntent = ref<IntentType>('unknown')

  /** 当前业务数据（SSE done 后填充） */
  const businessData = ref<BusinessData | null>(null)

  /** 当前消息中的 Tool 调用列表 */
  const toolCalls = ref<Map<string, ToolCallInfo>>(new Map())

  /** 当前消息中的 Graph Node 状态 */
  const graphNodes = ref<Map<string, GraphNodeInfo>>(new Map())

  /** 是否正在加载历史消息 */
  const isLoadingHistory = ref(false)

  /** 历史消息加载错误 */
  const historyError = ref<string | null>(null)

  /** 输入框内容 */
  const inputMessage = ref('')

  /** 当前附件列表 */
  const attachments = ref<string[]>([])
```

### 4.2 Getters

```typescript
  // ===== Getters =====

  /** 是否可以发送消息 */
  const canSend = computed<boolean>(() => {
    return inputMessage.value.trim().length > 0 && !isStreaming.value
  })

  /** 当前会话消息数量 */
  const messageCount = computed<number>(() => {
    return messages.value.length
  })

  /** 最后一条 assistant 消息 */
  const lastAssistantMessage = computed<ChatMessage | null>(() => {
    for (let i = messages.value.length - 1; i >= 0; i--) {
      if (messages.value[i].role === 'assistant') {
        return messages.value[i]
      }
    }
    return null
  })

  /** 是否是空对话 */
  const isConversationEmpty = computed<boolean>(() => {
    return messages.value.length === 0
  })
```

### 4.3 Actions

```typescript
  // ===== Actions =====

  /**
   * 添加一条消息到消息列表
   */
  function addMessage(message: ChatMessage): void {
    messages.value.push(message)
  }

  /**
   * 更新指定消息
   */
  function updateMessage(messageId: string, updates: Partial<ChatMessage>): void {
    const index = messages.value.findIndex((m) => m.id === messageId)
    if (index !== -1) {
      messages.value[index] = { ...messages.value[index], ...updates }
    }
  }

  /**
   * 创建用户消息并添加到列表
   */
  function sendUserMessage(content: string): ChatMessage {
    const message: ChatMessage = {
      id: uuidv4(),
      role: 'user',
      content,
      timestamp: Date.now(),
    }
    messages.value.push(message)
    return message
  }

  /**
   * 创建 assistant 占位消息（流式开始前）
   */
  function createAssistantPlaceholder(): ChatMessage {
    const message: ChatMessage = {
      id: uuidv4(),
      role: 'assistant',
      content: '',
      timestamp: Date.now(),
    }
    messages.value.push(message)
    return message
  }

  /**
   * 开始流式对话
   */
  function startStreaming(): void {
    isStreaming.value = true
    streamingContent.value = ''
    currentIntent.value = 'unknown'
    businessData.value = null
    toolCalls.value = new Map()
    graphNodes.value = new Map()
  }

  /**
   * 追加流式文本内容
   */
  function appendStreamingContent(token: string): void {
    streamingContent.value += token
  }

  /**
   * 处理 SSE 事件
   */
  function handleSSEEvent(event: SSEEvent): void {
    switch (event.type) {
      case 'token':
        appendStreamingContent(event.data.content as string)
        break

      case 'tool_call':
        toolCalls.value.set(event.data.tool as string, {
          tool: event.data.tool as string,
          params: event.data.params as Record<string, unknown>,
          status: 'running',
        })
        break

      case 'tool_result':
        toolCalls.value.set(event.data.tool as string, {
          tool: event.data.tool as string,
          params: toolCalls.value.get(event.data.tool as string)?.params || {},
          result: event.data.result as Record<string, unknown>,
          status: 'completed',
        })
        break

      case 'graph_node':
        graphNodes.value.set(event.data.node as string, {
          node: event.data.node as string,
          status: event.data.status as 'started' | 'completed' | 'error',
        })
        break

      case 'error':
        // 流式错误由 useSSE 层处理后，通过 finalizeStreamError 设置
        break

      case 'done':
        finalizeStreaming()
        break
    }
  }

  /**
   * 流式结束，完成消息处理
   */
  function finalizeStreaming(): void {
    isStreaming.value = false

    // 更新最后一条 assistant 消息的 content
    const lastMsg = lastAssistantMessage.value
    if (lastMsg && lastMsg.role === 'assistant') {
      updateMessage(lastMsg.id, { content: streamingContent.value })
    }

    // 流式内容重置（保留在消息中）
    streamingContent.value = ''
    inputMessage.value = ''
    attachments.value = []
  }

  /**
   * 处理流式错误
   */
  function handleStreamError(errorMessage: string): void {
    isStreaming.value = false

    // 更新最后一条 assistant 消息为错误状态
    const lastMsg = lastAssistantMessage.value
    if (lastMsg && lastMsg.role === 'assistant') {
      updateMessage(lastMsg.id, {
        content: `⚠️ ${errorMessage}`,
      })
    }
  }

  /**
   * 设置当前意图
   */
  function setIntent(intent: IntentType): void {
    currentIntent.value = intent
  }

  /**
   * 设置业务数据
   */
  function setBusinessData(data: BusinessData): void {
    businessData.value = data
  }

  /**
   * 创建新会话
   */
  function createNewSession(): void {
    currentSessionId.value = ''
    messages.value = []
    currentIntent.value = 'unknown'
    businessData.value = null
    inputMessage.value = ''
    attachments.value = []
    streamingContent.value = ''
    isStreaming.value = false
  }

  /**
   * 切换到指定会话
   */
  function switchSession(sessionId: string): void {
    if (currentSessionId.value === sessionId) return

    currentSessionId.value = sessionId
    messages.value = []
    currentIntent.value = 'unknown'
    businessData.value = null
    isLoadingHistory.value = true
    historyError.value = null
  }

  /**
   * 加载历史消息完成
   */
  function setHistoryMessages(historyMessages: ChatMessage[]): void {
    messages.value = historyMessages
    isLoadingHistory.value = false
  }

  /**
   * 加载历史消息失败
   */
  function setHistoryError(error: string): void {
    historyError.value = error
    isLoadingHistory.value = false
  }

  /**
   * 删除会话
   */
  function removeSession(sessionId: string): void {
    sessions.value = sessions.value.filter((s) => s.session_id !== sessionId)
    if (currentSessionId.value === sessionId) {
      createNewSession()
    }
  }

  /**
   * 添加附件
   */
  function addAttachment(fileUrl: string): void {
    attachments.value.push(fileUrl)
  }

  /**
   * 移除附件
   */
  function removeAttachment(index: number): void {
    attachments.value.splice(index, 1)
  }

  /**
   * 重置整个对话状态
   */
  function resetChat(): void {
    currentSessionId.value = ''
    sessions.value = []
    messages.value = []
    isStreaming.value = false
    streamingContent.value = ''
    currentIntent.value = 'unknown'
    businessData.value = null
    toolCalls.value = new Map()
    graphNodes.value = new Map()
    isLoadingHistory.value = false
    historyError.value = null
    inputMessage.value = ''
    attachments.value = []
  }

  return {
    // State
    currentSessionId,
    sessions,
    isLoadingSessions,
    messages,
    isStreaming,
    streamingContent,
    currentIntent,
    businessData,
    toolCalls,
    graphNodes,
    isLoadingHistory,
    historyError,
    inputMessage,
    attachments,
    // Getters
    canSend,
    messageCount,
    lastAssistantMessage,
    isConversationEmpty,
    // Actions
    addMessage,
    updateMessage,
    sendUserMessage,
    createAssistantPlaceholder,
    startStreaming,
    appendStreamingContent,
    handleSSEEvent,
    finalizeStreaming,
    handleStreamError,
    setIntent,
    setBusinessData,
    createNewSession,
    switchSession,
    setHistoryMessages,
    setHistoryError,
    removeSession,
    addAttachment,
    removeAttachment,
    resetChat,
  }
})
```

### 4.4 对话状态流转

```mermaid
stateDiagram-v2
    [*] --> Idle: 初始状态
    Idle --> Streaming: 用户发送消息

    state Streaming {
        [*] --> ReceivingToken: SSE event: token
        ReceivingToken --> ReceivingToken: 追加 token
        ReceivingToken --> ToolCall: SSE event: tool_call
        ToolCall --> ToolCall: 等待 tool_result
        ToolCall --> ReceivingToken: SSE event: tool_result
        ReceivingToken --> Done: SSE event: done
        ReceivingToken --> StreamError: SSE event: error / 连接中断
    }

    Streaming --> Idle: 流式完成 (finalizeStreaming)
    StreamError --> Idle: 显示错误消息

    Idle --> LoadingHistory: 切换会话
    LoadingHistory --> Idle: 历史加载完成
    LoadingHistory --> Idle: 历史加载失败
```

---

## 5. useAppStore — 应用全局状态

### 5.1 State

```typescript
// frontend/src/stores/app.ts

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useAppStore = defineStore('app', () => {
  // ===== State =====

  /** 侧边栏是否展开 */
  const sidebarCollapsed = ref(false)

  /** 全局加载状态（页面级加载，非对话流式） */
  const globalLoading = ref(false)

  /** 全局错误信息 */
  const globalError = ref<string | null>(null)

  /** 网络在线状态 */
  const isOnline = ref(navigator.onLine)

  /** 应用标题 */
  const appTitle = ref('采购智能 AI Agent 平台')
```

### 5.2 Getters

```typescript
  // ===== Getters =====

  /** 侧边栏宽度 */
  const sidebarWidth = computed<string>(() => {
    return sidebarCollapsed.value ? '64px' : '260px'
  })

  /** 是否有全局错误 */
  const hasGlobalError = computed<boolean>(() => {
    return globalError.value !== null
  })
```

### 5.3 Actions

```typescript
  // ===== Actions =====

  /** 切换侧边栏 */
  function toggleSidebar(): void {
    sidebarCollapsed.value = !sidebarCollapsed.value
  }

  /** 设置侧边栏展开/收起 */
  function setSidebarCollapsed(collapsed: boolean): void {
    sidebarCollapsed.value = collapsed
  }

  /** 设置全局加载 */
  function setGlobalLoading(loading: boolean): void {
    globalLoading.value = loading
  }

  /** 设置全局错误 */
  function setGlobalError(error: string | null): void {
    globalError.value = error
  }

  /** 清除全局错误 */
  function clearGlobalError(): void {
    globalError.value = null
  }

  /** 更新网络状态 */
  function setOnlineStatus(online: boolean): void {
    isOnline.value = online
  }

  /** 初始化网络状态监听 */
  function initNetworkListener(): void {
    window.addEventListener('online', () => setOnlineStatus(true))
    window.addEventListener('offline', () => setOnlineStatus(false))
  }

  return {
    // State
    sidebarCollapsed,
    globalLoading,
    globalError,
    isOnline,
    appTitle,
    // Getters
    sidebarWidth,
    hasGlobalError,
    // Actions
    toggleSidebar,
    setSidebarCollapsed,
    setGlobalLoading,
    setGlobalError,
    clearGlobalError,
    setOnlineStatus,
    initNetworkListener,
  }
})
```

---

## 6. 持久化策略

### 6.1 持久化内容

| Store | 持久化字段 | 存储位置 | 说明 |
|-------|----------|---------|------|
| authStore | `accessToken` | localStorage | Access Token |
| authStore | `refreshToken` | localStorage | Refresh Token |
| authStore | `user` | 不持久化 | 每次从 API 获取 |
| chatStore | 全部 | 不持久化 | 对话状态仅内存级 |
| appStore | `sidebarCollapsed` | localStorage | 侧边栏偏好 |
| appStore | 其他 | 不持久化 | 临时状态 |

### 6.2 持久化实现

不引入 `pinia-plugin-persistedstate`，直接在 Store 中手动管理：

```typescript
// authStore 中
function setToken(access: string, refresh: string): void {
  accessToken.value = access
  refreshToken.value = refresh
  // 手动持久化
  localStorage.setItem('access_token', access)
  localStorage.setItem('refresh_token', refresh)
}

// appStore 中
function setSidebarCollapsed(collapsed: boolean): void {
  sidebarCollapsed.value = collapsed
  localStorage.setItem('sidebar_collapsed', String(collapsed))
}
```

---

## 7. Store 使用规范

### 7.1 在组件中使用

```typescript
// ✅ 正确：在 setup 中使用 useXxxStore()
import { useAuthStore } from '@/stores/auth'
const authStore = useAuthStore()

// ✅ 正确：在 composable 中使用
import { useChatStore } from '@/stores/chat'
const chatStore = useChatStore()

// ❌ 错误：在 .ts 文件顶层使用（必须在 setup 上下文中）
// const authStore = useAuthStore()  // 报错！

// ✅ 正确：在 .ts 文件中通过传参获取
export function someUtil(authStore: ReturnType<typeof useAuthStore>) {
  // ...
}
```

### 7.2 Store 解构

```typescript
// ✅ 正确：使用 storeToRefs 保持响应性
import { storeToRefs } from 'pinia'
const { isLoggedIn, user } = storeToRefs(authStore)

// ✅ 正确：Action 直接解构
const { login, logout } = authStore

// ❌ 错误：直接解构会丢失响应性
// const { isLoggedIn } = authStore  // 不响应式！
```

---

## 8. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，3 个 Store 完整设计 |
