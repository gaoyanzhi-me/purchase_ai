# 02 页面设计

> **文档版本:** v1.0
>
> **所属阶段:** Phase 06 — Frontend
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 02 全部文档 / Phase 03 全部文档 / Phase 06 01_FRONTEND_ARCHITECTURE.md
>
> **冻结原则:** 本文档定义的页面数量（4 个）、页面布局、交互流程为最终版本。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增页面（固定 4 个页面：LoginView / ChatView）。
严禁修改页面整体布局结构。
严禁修改页面间的路由跳转逻辑。
严禁在页面组件中直接操作 localStorage（必须通过 Store）。
严禁在页面组件中直接调用 fetch/axios（必须通过 api/ 层）。
严禁在页面组件中包含复杂业务逻辑（抽取到 composables/）。
每个页面必须覆盖 Loading / Error / Empty / Normal 四种状态。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台全部页面的完整设计，包括：

- 登录页设计（LoginView）
- 主对话页设计（ChatView，含 3 个业务子视图）
- 每个页面的完整布局
- 组件树与 Props 传递
- 状态管理与数据流
- 完整交互流程（Mermaid 序列图）
- Loading / Error / Empty 状态设计

---

## 2. 全局页面状态约定

所有页面的数据展示组件统一遵循以下状态模型：

```
状态机:
  idle → loading → success (data)
                  → error (message + retry)
                  → empty (提示文案)

实现约定:
  - 每个数据组件接收 loading / error / isEmpty / data 四个 Props
  - 组件内部根据状态渲染不同视图
  - 重试逻辑交给父组件（页面级），通过 $emit('retry') 冒泡
```

### 2.1 通用状态组件规范

| 状态 | 组件 | 视觉表现 |
|------|------|---------|
| Loading | LoadingState | Element Plus `<el-skeleton>` 骨架屏，模拟真实内容布局 |
| Error | ErrorState | 错误图标 + 错误消息 + 「重试」按钮 |
| Empty | EmptyState | 空数据图标 + 引导文案 |
| Data | 业务组件 | 正常数据展示 |

---

## 3. 页面 1：登录页（LoginView）

### 3.1 页面概述

| 属性 | 值 |
|------|-----|
| 路由路径 | `/login` |
| 认证要求 | 无需认证（公开页面） |
| 页面标题 | 采购智能 AI Agent 平台 |
| 页面描述 | 用户输入用户名和密码完成 JWT 登录 |

### 3.2 布局设计

```
┌──────────────────────────────────────────────────────────┐
│                  （渐变背景 #667eea → #764ba2）              │
│                                                          │
│                    ┌──────────────────┐                   │
│                    │    🔷 Logo 图标    │                   │
│                    │  采购智能 AI Agent │                   │
│                    │      平台         │                   │
│                    │                  │                   │
│                    │  ┌────────────┐  │                   │
│                    │  │ 👤 用户名   │  │                   │
│                    │  └────────────┘  │                   │
│                    │  ┌────────────┐  │                   │
│                    │  │ 🔒 密码    │  │                   │
│                    │  └────────────┘  │                   │
│                    │  ┌────────────┐  │                   │
│                    │  │   登  录   │  │                   │
│                    │  └────────────┘  │                   │
│                    │                  │                   │
│                    │  ⚠ 错误提示区域   │                   │
│                    └──────────────────┘                   │
│                     420px 宽，白色卡片，圆角阴影              │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

### 3.3 组件树

```
LoginView.vue
├── el-form (登录表单容器)
│   ├── el-form-item (用户名)
│   │   └── el-input (v-model="loginForm.username")
│   ├── el-form-item (密码)
│   │   └── el-input (type="password", show-password)
│   └── el-form-item (按钮)
│       └── el-button (type="primary", :loading="loading")
└── el-alert (v-if="errorMessage", type="error")
```

### 3.4 状态管理

| 状态 | 变量 | 类型 | 初始值 | 说明 |
|------|------|------|--------|------|
| 表单数据 | `loginForm` | `reactive({ username, password })` | `{ username: '', password: '' }` | 登录表单双向绑定 |
| 加载状态 | `loading` | `ref<boolean>` | `false` | 登录按钮 loading |
| 错误信息 | `errorMessage` | `ref<string>` | `''` | 登录失败错误消息 |
| 表单引用 | `formRef` | `ref<FormInstance>` | `null` | 表单校验实例 |

### 3.5 交互流程

```mermaid
sequenceDiagram
    participant U as 用户
    participant V as LoginView
    participant S as useAuthStore
    participant A as auth.ts API
    participant R as VueRouter

    U->>V: 输入用户名 + 密码
    U->>V: 点击「登录」或按 Enter
    V->>V: formRef.validate() 表单校验
    alt 校验失败
        V-->>U: 输入框下方显示红色提示文字
    end

    V->>V: loading = true
    V->>A: POST /api/v1/auth/login
    A-->>V: LoginResponse

    alt 登录失败
        A-->>V: throw Error(message)
        V->>V: errorMessage = error.message
        V->>V: loading = false
        V-->>U: 显示红色错误 Alert
    end

    V->>S: setToken(access_token, refresh_token)
    V->>S: setUser(userInfo)
    V->>V: loading = false
    V->>R: router.push('/chat')
    R-->>U: 跳转到主对话页
```

### 3.6 状态设计

| 状态 | 条件 | 表现 |
|------|------|------|
| 默认 | 首次进入页面 | 空白表单，焦点在用户名输入框 |
| 校验错误 | 表单字段不满足 rules | 输入框下方红色提示，不发送请求 |
| 加载中 | `loading === true` | 登录按钮显示 spinner + "登录中..."，禁止点击 |
| 登录失败 | API 返回错误 | 表单上方显示 el-alert（type="error"），显示具体错误消息 |
| 登录成功 | API 返回成功 | 跳转到 `/chat` |
| Token 已存在 | `localStorage` 中有有效 Token | 自动跳转到 `/chat`（由路由守卫处理） |

### 3.7 TypeScript 实现

```typescript
// frontend/src/views/login/LoginView.vue <script setup>

import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock } from '@element-plus/icons-vue'
import type { FormInstance, FormRules } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { loginApi } from '@/api/auth'
import type { LoginRequest } from '@/types/auth'

const router = useRouter()
const authStore = useAuthStore()

const formRef = ref<FormInstance>()
const loading = ref(false)
const errorMessage = ref('')

const loginForm = reactive<LoginRequest>({
  username: '',
  password: '',
})

const rules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 2, max: 50, message: '用户名长度 2-50 字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 128, message: '密码长度 6-128 字符', trigger: 'blur' },
  ],
}

async function handleLogin(): Promise<void> {
  errorMessage.value = ''
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    const response = await loginApi(loginForm)
    authStore.setToken(response.access_token, response.refresh_token)
    authStore.setUser({
      user_id: response.user_id,
      username: response.username,
      email: response.email,
      phone: null,
      avatar: response.avatar,
      is_active: true,
      last_login_at: null,
      created_at: '',
    })
    router.push('/chat')
  } catch (error: unknown) {
    const message = error instanceof Error ? error.message : '登录失败，请重试'
    errorMessage.value = message
  } finally {
    loading.value = false
  }
}
```

---

## 4. 页面 2：主对话页（ChatView）

### 4.1 页面概述

| 属性 | 值 |
|------|-----|
| 路由路径 | `/chat` |
| 认证要求 | 需要登录（路由守卫拦截） |
| 页面标题 | 采购智能 AI Agent |
| 页面描述 | 核心交互页面，SSE 流式对话 + 3 个业务视图动态切换 |

### 4.2 整体布局

```
┌──────────┬───────────────────────────────────────────────────┐
│          │  [AppHeader: Logo + 采购智能AI Agent + 用户+登出]   │
│          ├───────────────────────────────────────────────────┤
│ Sidebar  │                                                   │
│ 260px    │              ChatContainer                        │
│          │  ┌─────────────────────────────────────────────┐  │
│ ┌──────┐ │  │           MessageList (scroll)               │  │
│ │ 新建  │ │  │                                             │  │
│ │ 对话  │ │  │  [User Message Bubble]                      │  │
│ └──────┘ │  │  [Assistant Message Bubble]                  │  │
│          │  │    ├── Text Content (MarkdownRenderer)       │  │
│ ──────── │  │    └── Business Card (根据 intent 切换)       │  │
│ 会话列表  │ │  │        ├── RequirementResult               │  │
│ ┌──────┐ │  │        ├── SupplierResult                   │  │
│ │ 会话1 │ │  │        └── MatchResult                     │  │
│ │ 会话2 │ │  │  [User Message Bubble]                      │  │
│ │ 会话3 │ │  │  [Assistant Streaming...]                   │  │
│ └──────┘ │  │                                             │  │
│          │  └─────────────────────────────────────────────┘  │
│          │  ┌─────────────────────────────────────────────┐  │
│ 用户信息  │  │           ChatInput (fixed bottom)            │  │
│ 👤 admin │  │  [📎 上传] [📝 输入框..................] [📤]  │  │
│          │  └─────────────────────────────────────────────┘  │
└──────────┴───────────────────────────────────────────────────┘
```

### 4.3 组件树

```
ChatView.vue
├── AppLayout.vue
│   ├── AppHeader.vue
│   │   ├── Logo（项目 Logo + 标题）
│   │   └── UserMenu（头像 + 用户名 + 下拉：用户信息 / 登出）
│   ├── AppSidebar.vue
│   │   ├── NewChatButton（新建对话按钮）
│   │   ├── SessionList（会话列表）
│   │   │   └── SessionItem（单个会话项：标题 + 时间 + 删除）
│   │   └── UserInfoFooter（用户头像 + 用户名）
│   └── ChatContainer.vue
│       ├── MessageList（消息列表，el-scrollbar）
│       │   ├── ChatMessage（循环渲染）
│       │   │   ├── MessageBubble（消息气泡容器）
│       │   │   │   ├── MarkdownRenderer（文本 / Markdown 渲染）
│       │   │   │   ├── StreamingText（流式文本逐字渲染）
│       │   │   │   ├── ToolCallCard（MCP Tool 调用卡片）
│       │   │   │   ├── GraphNodeCard（Graph Node 状态卡片）
│       │   │   │   ├── RequirementResult（需求澄清结果，v-if="intent==='requirement'"）
│       │   │   │   ├── SupplierResult（供应商评估结果，v-if="intent==='supplier'"）
│       │   │   │   └── MatchResult（三单匹配结果，v-if="intent==='three_way_match'"）
│       │   │   └── LoadingState（v-if="isStreaming && 等待首token"）
│       │   └── EmptyState（v-if="messages.length === 0"）
│       └── ChatInput.vue
│           ├── FileUploader（文件上传按钮 + 已选文件标签）
│           ├── el-input（textarea，自动伸缩）
│           └── SendButton（发送按钮，:disabled="!canSend"）
```

### 4.4 状态管理

| 状态 | Store | 字段 | 类型 | 说明 |
|------|-------|------|------|------|
| 当前会话 | chatStore | `currentSessionId` | `string` | 当前活跃会话 ID |
| 会话列表 | chatStore | `sessions` | `ChatSession[]` | 侧边栏会话列表 |
| 消息列表 | chatStore | `messages` | `ChatMessage[]` | 当前会话的所有消息 |
| 流式状态 | chatStore | `isStreaming` | `boolean` | 是否正在接收 SSE |
| 流式内容 | chatStore | `streamingContent` | `string` | 正在接收的流式文本 |
| 当前意图 | chatStore | `currentIntent` | `IntentType` | 当前对话的意图分类 |
| 输入内容 | chatStore | `inputMessage` | `string` | 输入框绑定值 |
| 用户信息 | authStore | `user` | `UserInfo \| null` | 当前登录用户 |
| 全局加载 | appStore | `globalLoading` | `boolean` | 全局加载动画 |

### 4.5 完整交互流程

#### 4.5.1 发送消息主流程

```mermaid
sequenceDiagram
    participant U as 用户
    participant CI as ChatInput
    participant CS as ChatStore
    participant SSE as useSSE
    participant API as chat.ts API
    participant ML as MessageList
    participant MR as MarkdownRenderer
    participant BC as BusinessCard

    U->>CI: 输入文本 + 点击发送
    CI->>CI: 校验（非空、非streaming）
    CI->>CS: addMessage(user message)
    CS->>ML: 渲染用户消息气泡

    CI->>CS: isStreaming = true
    CI->>CS: addMessage(assistant placeholder)

    CS->>SSE: startStream(sessionId, message)
    SSE->>API: POST /api/v1/chat/stream（SSE 连接）

    loop SSE 事件流
        API-->>SSE: event: token
        SSE->>CS: appendStreamingContent(token.content)
        CS->>MR: 更新流式文本

        API-->>SSE: event: tool_call
        SSE->>CS: addToolCall(tool, params)
        CS->>ML: 渲染 ToolCallCard

        API-->>SSE: event: tool_result
        SSE->>CS: updateToolCall(tool, result)
        CS->>ML: 更新 ToolCallCard 状态

        API-->>SSE: event: graph_node
        SSE->>CS: updateNodeStatus(node, status)
        CS->>ML: 渲染/更新 GraphNodeCard

        API-->>SSE: event: error
        SSE->>CS: setStreamError(error)
        CS->>ML: 渲染 ErrorState

        API-->>SSE: event: done
        SSE->>CS: finalizeStreaming()
        CS->>CS: isStreaming = false
        CS->>CS: 判断 intent → 渲染对应 BusinessCard
        CS->>BC: 渲染业务卡片
    end
```

#### 4.5.2 新建对话流程

```mermaid
sequenceDiagram
    participant U as 用户
    participant SB as AppSidebar
    participant CS as ChatStore
    participant CV as ChatView

    U->>SB: 点击「新建对话」
    SB->>CS: createNewSession()
    CS->>CS: currentSessionId = ''
    CS->>CS: messages = []
    CS->>CS: currentIntent = ''
    CS->>CV: 重置视图状态
    CV-->>U: 空白对话区 + 空状态提示
```

#### 4.5.3 切换会话流程

```mermaid
sequenceDiagram
    participant U as 用户
    participant SL as SessionList
    participant CS as ChatStore
    participant A as chat.ts API

    U->>SL: 点击某个会话项
    SL->>CS: switchSession(sessionId)
    CS->>CS: currentSessionId = sessionId
    CS->>CS: isLoadingHistory = true
    CS->>A: GET /api/v1/chat/history
    A-->>CS: 历史消息列表
    CS->>CS: messages = historyMessages
    CS->>CS: isLoadingHistory = false
    CS-->>U: 渲染历史消息
```

### 4.6 页面状态设计

| 状态 | 条件 | 表现 |
|------|------|------|
| 未开始对话 | `messages.length === 0` | 对话区中央显示 EmptyState：「欢迎使用采购智能 AI Agent，请输入您的采购需求」 |
| 加载历史消息 | `isLoadingHistory === true` | 消息列表顶部显示 LoadingState 骨架屏 |
| 正在流式输出 | `isStreaming === true` | 最后一条 assistant 消息实时更新，输入框禁用 |
| 流式完成 | `isStreaming === false && 有结果` | 显示完整消息 + 业务卡片 |
| 流式错误 | SSE 连接异常 | assistant 消息替换为 ErrorState：「连接中断，请重试」+ 重试按钮 |
| 会话列表为空 | `sessions.length === 0` | 侧边栏显示 EmptyState：「暂无对话记录」 |
| 加载会话列表失败 | API 错误 | 侧边栏显示 ErrorState：「加载失败」+ 重试按钮 |
| 网络断开 | `navigator.onLine === false` | 全局顶部显示警告条：「网络连接已断开」 |

---

## 5. 业务子视图设计

主对话页的 3 个业务子视图通过 assistant 消息气泡内的 BusinessCard 组件展示，根据 `currentIntent` 动态切换。

### 5.1 需求澄清视图（RequirementResult）

#### 5.1.1 触发条件

- `currentIntent === 'requirement'`
- SSE `done` 事件中 `data.intent === 'requirement'`

#### 5.1.2 组件树

```
RequirementResult.vue
├── el-card (需求概述)
│   ├── 需求类别标签
│   ├── 完整度进度条（el-progress）
│   └── 需求摘要文本
├── ClarificationList.vue (澄清问题清单)
│   └── ClarificationItem (v-for)
│       ├── 字段名
│       ├── 问题描述
│       ├── 重要程度标签（el-tag: critical=红色 / high=橙色 / medium=蓝色）
│       └── 当前值（如有）
├── StockOverview.vue (库存概览，v-if="有库存数据")
│   ├── el-descriptions (库存描述列表)
│   └── 库存状态标签（充足=绿色 / 偏低=橙色 / 告急=红色）
├── BudgetCard.vue (预算卡片，v-if="有预算数据")
│   ├── 预算总额 / 已用 / 可用
│   ├── 使用率进度条
│   └── 预算状态标签
└── 异常提示列表 (v-if="anomalies.length > 0")
    └── AnomalyItem (v-for)
        ├── el-alert (type="warning" | "error")
        └── 异常描述 + 建议
```

#### 5.1.3 数据模型

```typescript
// 组件 Props
interface RequirementResultProps {
  loading: boolean
  error: string | null
  isEmpty: boolean
  data: RequirementResult | null
}
```

#### 5.1.4 状态设计

| 状态 | 表现 |
|------|------|
| Loading | 3 个 el-skeleton 卡片（模拟需求概述/澄清清单/库存预算） |
| Error | ErrorState：「需求分析失败，请重试」+ 重试按钮 |
| Empty | EmptyState：「暂无可分析的需求信息」 |
| Data | 渲染完整需求澄清结果 |
| 澄清清单为空 | 「✅ 需求描述已足够清晰，无需补充信息」 |
| 无库存数据 | StockOverview 不渲染 |
| 无预算数据 | BudgetCard 不渲染 |
| 有异常 | 异常列表展示在底部 |

---

### 5.2 供应商评估视图（SupplierResult）

#### 5.2.1 触发条件

- `currentIntent === 'supplier'`
- SSE `done` 事件中 `data.intent === 'supplier'`

#### 5.2.2 组件树

```
SupplierResult.vue
├── el-tabs (多个供应商切换，每个 Tab = 一个供应商)
│   └── el-tab-pane (v-for="supplier in evaluations")
│       ├── ScoreCard.vue (六维度评分总览)
│       │   ├── 总分大数字 + 等级标签
│       │   ├── ScoreRadar.vue (六维度雷达图，纯 SVG)
│       │   └── ScoreDimension[] (每个维度一行)
│       │       ├── 维度名称
│       │       ├── el-progress (分数进度条)
│       │       └── 维度评语
│       └── RiskAlertList.vue (风险预警清单)
│           └── RiskItem (v-for)
│               ├── el-tag (critical=红 / high=橙 / medium=黄 / low=灰)
│               ├── 风险描述
│               └── 影响说明
├── SupplierRankTable.vue (综合排序表)
│   └── el-table
│       ├── 排名（el-tag 前三名高亮）
│       ├── 供应商名称
│       ├── 综合得分（带颜色条）
│       ├── 价格得分
│       ├── 交付得分
│       ├── 质量得分
│       └── 操作（查看详情 → 切换到对应 Tab）
└── 推荐建议文本（MarkdownRenderer）
```

#### 5.2.3 数据模型

```typescript
interface SupplierResultProps {
  loading: boolean
  error: string | null
  isEmpty: boolean
  evaluations: SupplierEvaluation[]
  recommendation: string
}
```

#### 5.2.4 状态设计

| 状态 | 表现 |
|------|------|
| Loading | 排序表骨架屏 + 评分卡片骨架屏 |
| Error | ErrorState：「供应商评估失败，请重试」 |
| Empty | EmptyState：「未找到匹配的供应商信息」 |
| Data（单个供应商） | 直接展示评分卡片 + 风险清单 + 建议，不显示排序表 |
| Data（多个供应商） | 排序表在上 + Tab 切换详情在下 |
| 无风险项 | 「✅ 该供应商未发现明显风险项」 |
| 评估建议为空 | 不渲染推荐建议区域 |

---

### 5.3 三单匹配视图（MatchResult）

#### 5.3.1 触发条件

- `currentIntent === 'three_way_match'`
- SSE `done` 事件中 `data.intent === 'three_way_match'`

#### 5.3.2 组件树

```
MatchResult.vue
├── MatchSummary.vue (匹配摘要卡片)
│   ├── MatchScoreGauge.vue (匹配得分仪表盘，纯 SVG 环形图)
│   ├── el-tag (匹配状态: matched=绿 / partial=橙 / mismatched=红)
│   └── 匹配统计（总维度 / 匹配 / 不匹配 / Critical / Warning / Info）
├── DiscrepancyTable.vue (差异明细表)
│   └── el-table
│       ├── 差异级别（el-tag 颜色区分）
│       ├── 匹配维度（数量/金额/物料/日期）
│       ├── 差异描述
│       ├── PO 值
│       ├── 入库单值
│       ├── 发票值
│       └── 处理建议
├── 三单来源信息（el-descriptions）
│   ├── 采购订单编号 + 日期 + 供应商
│   ├── 入库单编号 + 日期 + 仓库
│   └── 发票编号 + 日期 + 金额
└── 处理建议列表（el-timeline）
    └── el-timeline-item (v-for)
```

#### 5.3.3 文件上传入口

三单匹配支持文件上传（pdfplumber + Qwen-VL 解析），入口在 ChatInput 的 FileUploader 组件中：

```
ChatInput > FileUploader（仅在 intent 为 three_way_match 时可见）
  ├── Upload Area（拖拽上传区）
  │   ├── 上传图标 + 提示文案「拖拽文件到此处，或点击上传」
  │   ├── 支持格式：PDF / JPG / PNG
  │   └── 单文件最大 20MB
  ├── FilePreview（已选文件预览）
  │   ├── 文件图标 + 文件名 + 大小
  │   └── 删除按钮
  └── UploadProgress（上传进度条）
```

#### 5.3.4 数据模型

```typescript
interface MatchResultProps {
  loading: boolean
  error: string | null
  isEmpty: boolean
  data: MatchResult | null
}
```

#### 5.3.5 状态设计

| 状态 | 表现 |
|------|------|
| Loading | MatchSummary 骨架屏 + 差异表骨架屏 |
| Error | ErrorState：「三单匹配分析失败，请重试」 |
| Empty | EmptyState：「请输入采购订单/入库单/发票编号或上传文件开始匹配」 |
| Data（全部匹配） | 绿色匹配摘要 + 无差异明细 + 「✅ 三单信息完全一致，未发现差异」 |
| Data（部分差异） | 橙色摘要 + 差异明细表 + 处理建议 |
| Data（严重不匹配） | 红色摘要 + 差异明细表 + 紧急处理建议 |
| 文件上传中 | 上传进度条 + 已选文件预览 |
| 文件解析中 | 「正在解析文件内容...」loading 文案 |
| 文件解析失败 | ErrorState：「文件解析失败，请确认文件清晰可读」+ 重新上传按钮 |

---

## 6. 页面间导航流程

```mermaid
flowchart TD
    A[用户访问 /] --> B{localStorage<br/>有有效 Token?}
    B -->|是| C[自动跳转 /chat]
    B -->|否| D[/login 登录页]

    D --> E{登录成功?}
    E -->|是| C
    E -->|否| D

    C --> F[主对话页]
    F --> G{用户操作}
    G -->|发送消息| H[SSE 流式对话]
    G -->|新建对话| I[重置会话状态]
    G -->|切换会话| J[加载历史消息]
    G -->|登出| K[清空 Token → /login]
    G -->|Token 过期| L[自动刷新 Token]
    L -->|刷新成功| F
    L -->|刷新失败| D

    H --> M{SSE done 事件}
    M -->|intent=requirement| N[渲染需求澄清卡片]
    M -->|intent=supplier| O[渲染供应商评估卡片]
    M -->|intent=three_way_match| P[渲染三单匹配卡片]
    M -->|intent=unknown| Q[渲染引导文案]
```

---

## 7. 文件上传页面设计（内嵌在 ChatInput）

### 7.1 概述

文件上传不作为独立页面，而是作为 ChatInput 的一部分内嵌显示，仅在三单匹配场景下激活。

### 7.2 交互流程

```mermaid
sequenceDiagram
    participant U as 用户
    participant FU as FileUploader
    participant API as document.ts API
    participant CI as ChatInput
    participant CS as ChatStore

    U->>FU: 拖拽文件 / 点击上传
    FU->>FU: 校验文件类型（PDF/JPG/PNG）
    FU->>FU: 校验文件大小（≤20MB）
    alt 校验失败
        FU-->>U: 提示错误原因
    end

    FU->>FU: 显示文件预览
    FU->>FU: uploading = true
    FU->>API: POST /api/v1/documents/upload（FormData）
    API-->>FU: { file_url, file_name, file_size }

    alt 上传失败
        FU->>FU: error = error.message
        FU-->>U: 显示上传失败提示
    end

    FU->>CS: addAttachment(file_url)
    FU-->>U: 文件标签显示在输入框上方

    U->>CI: 点击发送
    CI->>CS: sendMessage(message, attachments)
```

### 7.3 状态设计

| 状态 | 表现 |
|------|------|
| 默认 | 文件上传按钮（仅三单匹配场景显示） |
| 拖拽悬停 | 上传区域高亮虚线边框 |
| 已选文件 | 文件图标 + 文件名 + 文件大小 + 删除按钮 |
| 上传中 | 进度条 + 百分比 |
| 上传完成 | 绿色对勾 + 「上传成功」 |
| 上传失败 | 红色叉号 + 错误消息 + 重试按钮 |

---

## 8. 异常处理汇总

| 异常场景 | 处理位置 | 处理方式 |
|---------|---------|---------|
| 登录表单校验失败 | LoginView | 输入框下方红色提示，不发送请求 |
| 用户名或密码错误 | LoginView | 表单上方 el-alert 错误提示 |
| 账号被禁用 | LoginView | 「用户已被禁用，请联系管理员」 |
| Access Token 过期 | Axios 拦截器 | 自动静默刷新，失败则跳转登录页 |
| Refresh Token 过期 | Axios 拦截器 | 清空 Token，跳转登录页 |
| SSE 连接中断 | useSSE composable | 自动重连（最多 3 次），失败后显示 ErrorState |
| SSE 返回 error 事件 | useSSE → ChatStore | 根据 error.code 显示对应错误消息 |
| 文件类型不支持 | FileUploader | 前端拦截，提示支持格式 |
| 文件过大 | FileUploader | 前端拦截，提示最大 20MB |
| 文件上传网络错误 | FileUploader | 显示错误 + 重试按钮 |
| 文件解析失败 | FileUploader | 「文件解析失败，请确认文件清晰可读」 |
| 网络断开 | App.vue 全局监听 | 顶部警告条：「网络连接已断开」 |
| 未知路由 | Vue Router | 重定向到 `/chat`（已登录）或 `/login`（未登录） |

---

## 9. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，4 个页面完整设计 |
