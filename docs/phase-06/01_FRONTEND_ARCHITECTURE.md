# 01 前端架构总览

> **文档版本:** v1.0
>
> **所属阶段:** Phase 06 — Frontend
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 02 全部文档 / Phase 03 全部文档 / Phase 04 全部文档 / Phase 05 全部文档
>
> **冻结原则:** 本文档定义的前端架构为最终版本，后续阶段不得修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改前端技术栈（Vue3 + TypeScript + Vite + Element Plus + Pinia + Vue Router）。
严禁新增前端依赖（除非本文档明确列出）。
严禁修改目录结构（除非本文档明确预留）。
严禁修改构建配置核心项（Vite 基础配置）。
严禁新增页面路由（4 个页面固定）。
严禁在组件中直接操作 localStorage（必须通过 Pinia Store）。
严禁在组件中编写原始 fetch/axios（必须通过 api/ 层）。
严禁使用 Options API（必须使用 Composition API + <script setup>）。
所有 .vue 文件必须使用 TypeScript。
所有组件必须覆盖 Loading / Error / Empty 三种状态。
```

---

## 1. 文档目标

定义 Purchase AI Agent Platform 前端的完整架构设计，包括：

- 前端四层架构（View → Store → API → Backend）
- 技术栈定型与版本约束
- 完整目录结构（与 Phase 05 精简后范围对齐）
- Vite 构建配置
- TypeScript 类型体系设计
- 开发环境与代理配置
- 与后端 API 的对接契约
- 全局设计约束

---

## 2. 前端四层架构

```
┌─────────────────────────────────────────────────────────────┐
│                      View 层 (views/)                        │
│  LoginView  │  ChatView  │  RequirementView  │               │
│  SupplierEvaluateView  │  ThreeWayMatchView                  │
├─────────────────────────────────────────────────────────────┤
│                    Component 层 (components/)                │
│  AppLayout  │  ChatContainer  │  ScoreCard  │  FileUploader  │
│  MarkdownRenderer  │  StreamingText  │  DiffTable           │
├─────────────────────────────────────────────────────────────┤
│                     Store 层 (stores/)                       │
│  useAuthStore  │  useChatStore  │  useAppStore              │
├─────────────────────────────────────────────────────────────┤
│                      API 层 (api/)                           │
│  Axios 实例  │  请求拦截器  │  响应拦截器  │  Token 刷新     │
│  auth.ts  │  chat.ts  │  document.ts  │  supplier.ts       │
├─────────────────────────────────────────────────────────────┤
│                   Backend (FastAPI)                          │
│  RESTful API (/api/v1/*)  │  SSE (/api/v1/chat/stream)      │
└─────────────────────────────────────────────────────────────┘
```

### 2.1 架构原则

| 原则 | 说明 |
|------|------|
| 单向数据流 | View → (dispatch) → Store → (mutate) → State → (render) → View |
| 关注点分离 | View 只负责渲染和事件，Store 负责状态，API 负责通信 |
| 组件原子化 | 每个组件只做一件事，复杂页面由组件组合而成 |
| 类型安全 | 所有 API 响应、Store State、组件 Props 必须有 TypeScript 类型 |
| 状态覆盖 | 每个数据组件必须处理 Loading / Error / Empty / Data 四种状态 |

### 2.2 架构 Mermaid 图

```mermaid
graph TB
    subgraph View["View 层"]
        Login["LoginView"]
        Chat["ChatView"]
        ReqView["RequirementView"]
        SupView["SupplierEvaluateView"]
        TWMView["ThreeWayMatchView"]
    end

    subgraph Component["Component 层"]
        Layout["AppLayout"]
        ChatBox["ChatContainer"]
        ScoreCard["ScoreCard"]
        FileUp["FileUploader"]
        Markdown["MarkdownRenderer"]
        Stream["StreamingText"]
        Diff["DiffTable"]
    end

    subgraph Store["Store 层"]
        AuthS["useAuthStore"]
        ChatS["useChatStore"]
        AppS["useAppStore"]
    end

    subgraph API["API 层"]
        Axios["Axios Instance"]
        AuthAPI["auth.ts"]
        ChatAPI["chat.ts"]
        DocAPI["document.ts"]
        SupAPI["supplier.ts"]
    end

    subgraph Backend["Backend"]
        REST["RESTful API"]
        SSE["SSE Stream"]
    end

    Login --> AuthS
    Chat --> ChatS
    Chat --> AppS
    ReqView --> ChatS
    SupView --> ChatS
    TWMView --> ChatS

    Chat --> ChatBox
    Chat --> Markdown
    Chat --> Stream
    SupView --> ScoreCard
    TWMView --> FileUp
    TWMView --> Diff

    AuthS --> AuthAPI
    ChatS --> ChatAPI
    ChatS --> DocAPI
    ChatS --> SupAPI

    AuthAPI --> Axios
    ChatAPI --> Axios
    DocAPI --> Axios
    SupAPI --> Axios

    Axios --> REST
    ChatAPI --> SSE
```

---

## 3. 技术栈定型

### 3.1 核心依赖

| 类别 | 技术 | 版本约束 | 用途 |
|------|------|---------|------|
| 框架 | Vue | ^3.4 | 渐进式 UI 框架 |
| 语言 | TypeScript | ^5.3 | 类型安全 |
| 构建 | Vite | ^5.0 | 开发服务器 + 构建 |
| UI 库 | Element Plus | ^2.5 | 企业级组件库 |
| 状态管理 | Pinia | ^2.1 | Vue3 官方状态管理 |
| 路由 | Vue Router | ^4.3 | SPA 路由 |
| HTTP | Axios | ^1.6 | HTTP 客户端 |
| Markdown | markdown-it | ^14.0 | Markdown 渲染 |
| 图标 | @element-plus/icons-vue | ^2.3 | Element Plus 图标集 |
| CSS | SCSS | - | CSS 预处理器（Vite 内置） |
| 工具 | @vueuse/core | ^10.7 | Vue 组合式工具集 |

### 3.2 开发依赖

| 类别 | 技术 | 版本约束 | 用途 |
|------|------|---------|------|
| 类型 | @types/node | ^20 | Node.js 类型声明 |
| 校验 | eslint | ^8.56 | 代码规范检查 |
| 格式化 | prettier | ^3.2 | 代码格式化 |
| Vue ESLint | eslint-plugin-vue | ^9.20 | Vue 文件 ESLint |
| TS ESLint | @typescript-eslint/* | ^6.19 | TypeScript ESLint 插件 |

### 3.3 禁止新增的技术

```
严禁引入以下技术（与后端架构不一致或过度设计）：
- React / Angular / Svelte（技术栈冲突）
- Vuex（已被 Pinia 替代）
- jQuery / Zepto（过时）
- Bootstrap / Tailwind CSS（与 Element Plus 冲突）
- moment.js / dayjs（使用原生 Intl API 或 Element Plus 内置日期处理）
- Lodash / Underscore（用 @vueuse/core 替代）
- Socket.io / WebSocket 库（使用 SSE，不需要 WebSocket）
- 任何状态机库（XState 等，用 Pinia 组合即可）
- 任何图表库（ECharts 等，项目无 Dashboard 需求）
```

---

## 4. 前端目录结构

基于 Phase 01 目录规范，根据 Phase 05 最终范围精简后的实际目录结构：

```text
frontend/
├── index.html                       # 入口 HTML
├── package.json                     # 依赖管理
├── tsconfig.json                    # TypeScript 配置
├── tsconfig.node.json               # Node 环境 TS 配置
├── vite.config.ts                   # Vite 构建配置
├── .env.development                 # 开发环境变量
├── .env.production                  # 生产环境变量
├── .eslintrc.cjs                    # ESLint 配置
├── .prettierrc.json                 # Prettier 配置
│
├── public/                          # 静态资源（不经过构建）
│   └── favicon.ico
│
└── src/
    ├── main.ts                      # Vue3 应用入口
    ├── App.vue                      # 根组件
    │
    ├── api/                         # API 请求层
    │   ├── index.ts                 # Axios 实例 + 拦截器（Token 注入/刷新/错误处理）
    │   ├── auth.ts                  # 认证 API（login / refresh / logout / me）
    │   ├── chat.ts                  # 对话 API（SSE stream / history）
    │   ├── document.ts              # 文档 API（upload）
    │   └── supplier.ts              # 供应商 API（list / evaluate）
    │
    ├── router/                      # 路由
    │   └── index.ts                 # Vue Router 配置 + 导航守卫
    │
    ├── stores/                      # Pinia 状态管理
    │   ├── auth.ts                  # 认证状态（token / user / login / logout / refresh）
    │   ├── chat.ts                  # 对话状态（messages / streaming / session）
    │   └── app.ts                   # 应用全局状态（sidebar / theme / loading）
    │
    ├── views/                       # 页面视图
    │   ├── login/
    │   │   └── LoginView.vue        # 登录页
    │   └── chat/
    │       └── ChatView.vue         # 主对话页（内含 3 个业务视图切换）
    │
    ├── components/                  # 公共组件
    │   ├── layout/
    │   │   ├── AppLayout.vue        # 主布局（顶栏 + 侧边栏 + 内容区）
    │   │   ├── AppHeader.vue        # 顶栏（Logo + 用户信息 + 登出）
    │   │   └── AppSidebar.vue        # 侧边栏（会话列表 + 新建对话）
    │   │
    │   ├── chat/
    │   │   ├── ChatContainer.vue    # 对话容器（消息列表 + 输入区）
    │   │   ├── ChatMessage.vue      # 消息气泡（区分 user/assistant/system）
    │   │   ├── ChatInput.vue        # 输入区（文本输入 + 文件上传 + 发送按钮）
    │   │   ├── MessageBubble.vue    # 单条消息气泡渲染
    │   │   ├── StreamingText.vue    # 流式文本逐字渲染
    │   │   ├── ToolCallCard.vue     # MCP Tool 调用卡片
    │   │   └── GraphNodeCard.vue    # Graph Node 执行状态卡片
    │   │
    │   ├── business/                # 业务展示组件
    │   │   ├── requirement/
    │   │   │   ├── RequirementResult.vue    # 需求澄清结果容器
    │   │   │   ├── ClarificationList.vue    # 澄清问题清单
    │   │   │   ├── BudgetCard.vue           # 预算状态卡片
    │   │   │   └── StockOverview.vue        # 库存概览
    │   │   │
    │   │   ├── supplier/
    │   │   │   ├── SupplierResult.vue       # 供应商评估结果容器
    │   │   │   ├── ScoreCard.vue            # 六维度评分卡片
    │   │   │   ├── ScoreRadar.vue           # 评分雷达图（纯 SVG）
    │   │   │   ├── SupplierRankTable.vue    # 供应商排序表
    │   │   │   └── RiskAlertList.vue        # 风险预警清单
    │   │   │
    │   │   └── threewaymatch/
    │   │       ├── MatchResult.vue          # 三单匹配结果容器
    │   │       ├── MatchSummary.vue         # 匹配摘要卡片
    │   │       ├── DiscrepancyTable.vue     # 差异明细表
    │   │       └── MatchScoreGauge.vue      # 匹配得分仪表盘（纯 SVG）
    │   │
    │   ├── common/
    │   │   ├── LoadingState.vue      # 加载态组件（骨架屏 + spinner）
    │   │   ├── ErrorState.vue        # 错误态组件（图标 + 消息 + 重试按钮）
    │   │   ├── EmptyState.vue        # 空状态组件（图标 + 提示文案）
    │   │   ├── FileUploader.vue      # 文件上传组件（拖拽 + 进度 + 预览）
    │   │   └── MarkdownRenderer.vue  # Markdown 渲染组件
    │   │
    │   └── icons/
    │       └── PurchaseIcon.vue      # 项目自定义图标
    │
    ├── composables/                  # 组合式函数
    │   ├── useSSE.ts                 # SSE 流式消费（连接/重连/事件解析）
    │   ├── useChat.ts                # 对话业务逻辑封装
    │   └── useFileUpload.ts          # 文件上传业务封装
    │
    ├── types/                        # TypeScript 类型定义
    │   ├── api.ts                    # API 通用响应类型
    │   ├── auth.ts                   # 认证相关类型
    │   ├── chat.ts                   # 对话相关类型（Message / Session / SSE Event）
    │   ├── requirement.ts            # 需求澄清业务类型
    │   ├── supplier.ts               # 供应商评估业务类型
    │   ├── threewaymatch.ts          # 三单匹配业务类型
    │   └── common.ts                 # 通用类型
    │
    ├── utils/                        # 工具函数
    │   ├── request.ts                # Axios 实例创建（供 api/index.ts 引用）
    │   ├── storage.ts                # localStorage 安全封装（带 try-catch）
    │   ├── format.ts                 # 数字/日期/金额格式化
    │   └── validator.ts              # 表单校验规则
    │
    └── styles/                       # 全局样式
        ├── variables.scss            # SCSS 变量（颜色/字号/间距/阴影）
        ├── reset.scss                # 样式重置
        ├── global.scss               # 全局样式（排版/滚动条/过渡动画）
        └── element-overrides.scss    # Element Plus 样式覆盖
```

### 4.1 与 Phase 01 目录规范的差异说明

Phase 01 的目录规范基于"全量范围"设计，Phase 05 砍掉了 Dashboard / RBAC / 用户管理 / 系统设置 / 智能问答等模块，目录相应精简：

| Phase 01 目录 | Phase 06 调整 | 原因 |
|---------------|--------------|------|
| views/dashboard/ | 删除 | Dashboard 已砍 |
| views/supplier/ | 删除，合并到 views/chat/ | 供应商评估通过对话展示 |
| views/document/ | 删除，文件上传内嵌 ChatInput | 三单匹配内嵌文件上传 |
| views/user/ | 删除 | 无用户中心 |
| views/system/ | 删除 | 无系统设置 UI |
| components/chat/QA* | 删除 | QA Graph 已砍 |
| components/chat/Contract* | 删除 | Contract Graph 已砍（改为 ThreeWayMatch） |
| api/user.ts | 删除 | 无用户管理 API |
| api/role.ts | 删除 | 无 RBAC |
| api/permission.ts | 删除 | 无权限管理 |
| api/dashboard.ts | 删除 | 无仪表盘 |
| api/system.ts | 删除 | 无系统设置 |
| stores/user.ts | 删除 | 用户信息合并到 auth store |
| composables/useAuth.ts | 删除 | 认证逻辑在 auth store 中 |
| composables/usePermission.ts | 删除 | 无 RBAC |
| composables/usePagination.ts | 删除 | 无分页列表页面 |
| types/user.ts | 删除 | 用户类型合并到 auth.ts |
| components/layout/Footer.vue | 删除 | 单页对话应用不需要 Footer |

---

## 5. Vite 构建配置

### 5.1 vite.config.ts

```typescript
// frontend/vite.config.ts

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],

  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
    },
  },

  server: {
    port: 5173,
    host: '0.0.0.0',
    // 代理配置：开发环境将 /api 请求转发到 FastAPI 后端
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        // SSE 需要禁用缓冲
        configure: (proxy) => {
          proxy.on('proxyReq', (proxyReq, req) => {
            if (req.headers.accept === 'text/event-stream') {
              proxyReq.setHeader('Connection', 'keep-alive')
              proxyReq.setHeader('Cache-Control', 'no-cache')
            }
          })
        },
      },
    },
  },

  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    sourcemap: false,
    // 分包策略
    rollupOptions: {
      output: {
        manualChunks: {
          'element-plus': ['element-plus'],
          'vue-vendor': ['vue', 'vue-router', 'pinia'],
        },
      },
    },
  },

  css: {
    preprocessorOptions: {
      scss: {
        // 全局注入 SCSS 变量
        additionalData: `@use "@/styles/variables.scss" as *;`,
      },
    },
  },
})
```

### 5.2 tsconfig.json

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "strict": true,
    "jsx": "preserve",
    "sourceMap": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "esModuleInterop": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "skipLibCheck": true,
    "noEmit": true,
    "baseUrl": ".",
    "paths": {
      "@/*": ["src/*"]
    },
    "types": ["node"]
  },
  "include": [
    "src/**/*.ts",
    "src/**/*.d.ts",
    "src/**/*.tsx",
    "src/**/*.vue",
    "env.d.ts"
  ],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

### 5.3 .env.development

```env
# 前端开发环境变量
VITE_API_BASE_URL=/api/v1
VITE_APP_TITLE=采购智能 AI Agent 平台
VITE_SSE_TIMEOUT=120000
```

### 5.4 .env.production

```env
# 前端生产环境变量
VITE_API_BASE_URL=/api/v1
VITE_APP_TITLE=采购智能 AI Agent 平台
VITE_SSE_TIMEOUT=120000
```

---

## 6. TypeScript 类型体系

### 6.1 类型文件组织

```
types/
├── common.ts         # 基础类型（ApiResponse / Pagination / ID）
├── auth.ts           # 认证类型（LoginRequest / LoginResponse / UserInfo）
├── chat.ts           # 对话类型（Message / Session / SSEEvent / Intent）
├── requirement.ts    # 需求澄清类型（RequirementResult / ClarificationItem）
├── supplier.ts       # 供应商评估类型（SupplierScore / ScoreDimension / RiskItem）
└── threewaymatch.ts  # 三单匹配类型（MatchResult / DiscrepancyItem）
```

### 6.2 核心类型定义

#### common.ts

```typescript
// frontend/src/types/common.ts

/** 统一 API 响应结构（解包前） */
export interface ApiResponse<T = unknown> {
  code: number
  message: string
  data: T
}

/** 分页数据结构 */
export interface PaginatedData<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

/** 资源 ID */
export type ID = number | string

/** 加载状态联合类型 */
export type AsyncState = 'idle' | 'loading' | 'success' | 'error'

/** 组件加载状态 Props */
export interface LoadingProps {
  loading: boolean
  error: string | null
  isEmpty: boolean
}
```

#### auth.ts

```typescript
// frontend/src/types/auth.ts

/** 登录请求 */
export interface LoginRequest {
  username: string
  password: string
}

/** 登录响应 */
export interface LoginResponse {
  user_id: number
  username: string
  email: string
  avatar: string | null
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

/** Token 刷新请求 */
export interface TokenRefreshRequest {
  refresh_token: string
}

/** Token 刷新响应 */
export interface TokenRefreshResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

/** 用户信息 */
export interface UserInfo {
  user_id: number
  username: string
  email: string
  phone: string | null
  avatar: string | null
  is_active: boolean
  last_login_at: string | null
  created_at: string
}
```

#### chat.ts

```typescript
// frontend/src/types/chat.ts

/** 消息角色 */
export type MessageRole = 'user' | 'assistant' | 'system' | 'tool'

/** 对话消息 */
export interface ChatMessage {
  id: string
  role: MessageRole
  content: string
  timestamp: number
  // assistant 消息可能包含结构化卡片
  cards?: BusinessCard[]
  // tool 消息包含 MCP 调用信息
  toolCall?: ToolCallInfo
  // graph 消息包含节点状态
  graphNode?: GraphNodeInfo
}

/** 业务卡片类型 */
export type BusinessCardType = 'requirement' | 'supplier_score' | 'match_report'

/** 业务卡片 */
export interface BusinessCard {
  type: BusinessCardType
  title: string
  data: Record<string, unknown>
}

/** MCP Tool 调用信息 */
export interface ToolCallInfo {
  tool: string
  params: Record<string, unknown>
  result?: Record<string, unknown>
  status: 'running' | 'completed' | 'error'
}

/** Graph Node 执行信息 */
export interface GraphNodeInfo {
  node: string
  status: 'started' | 'completed' | 'error'
}

/** SSE 事件类型 */
export type SSEEventType =
  | 'token'
  | 'tool_call'
  | 'tool_result'
  | 'graph_node'
  | 'error'
  | 'done'

/** SSE 事件数据 */
export interface SSEEvent {
  type: SSEEventType
  data: Record<string, unknown>
}

/** 意图分类结果 */
export type IntentType = 'requirement' | 'supplier' | 'three_way_match' | 'unknown'

/** 对话会话 */
export interface ChatSession {
  session_id: string
  title: string
  message_count: number
  created_at: string
  last_active_at: string
}

/** 对话流式请求 */
export interface ChatStreamRequest {
  message: string
  session_id: string
  attachments?: string[]
}

/** 对话历史请求 */
export interface ChatHistoryRequest {
  session_id: string
  page: number
  page_size: number
}
```

#### requirement.ts

```typescript
// frontend/src/types/requirement.ts

/** 需求澄清结果 */
export interface RequirementResult {
  category: string
  is_clear: boolean
  completeness_score: number
  clarification_items: ClarificationItem[]
  anomalies: AnomalyItem[]
  summary: string
}

/** 澄清问题项 */
export interface ClarificationItem {
  id: string
  field: string
  question: string
  importance: 'critical' | 'high' | 'medium'
  current_value: string | null
}

/** 异常项 */
export interface AnomalyItem {
  type: string
  description: string
  severity: 'warning' | 'error'
  suggestion: string
}

/** 库存概览 */
export interface StockOverview {
  item_name: string
  current_stock: number
  safety_stock: number
  status: 'sufficient' | 'low' | 'critical'
}

/** 预算状态 */
export interface BudgetStatus {
  department: string
  budget_total: number
  budget_used: number
  budget_available: number
  usage_rate: number
  status: 'available' | 'insufficient' | 'exceeded'
}
```

#### supplier.ts

```typescript
// frontend/src/types/supplier.ts

/** 评分维度 */
export interface ScoreDimension {
  name: string
  label: string
  score: number
  max_score: number
  weight: number
  comment: string
}

/** 供应商评估结果 */
export interface SupplierEvaluation {
  supplier_id: string
  supplier_name: string
  total_score: number
  rank: number
  dimensions: ScoreDimension[]
  risks: RiskItem[]
  recommendation: string
}

/** 风险项 */
export interface RiskItem {
  type: string
  description: string
  level: 'critical' | 'high' | 'medium' | 'low'
  impact: string
}

/** 供应商排序项 */
export interface SupplierRankItem {
  supplier_id: string
  supplier_name: string
  total_score: number
  rank: number
  price_score: number
  delivery_score: number
  quality_score: number
}
```

#### threewaymatch.ts

```typescript
// frontend/src/types/threewaymatch.ts

/** 差异级别 */
export type DiscrepancyLevel = 'critical' | 'warning' | 'info'

/** 匹配维度 */
export type MatchDimension = 'quantity' | 'amount' | 'item' | 'date'

/** 差异项 */
export interface DiscrepancyItem {
  id: string
  dimension: MatchDimension
  level: DiscrepancyLevel
  description: string
  po_value: string
  receipt_value: string
  invoice_value: string
  suggestion: string
}

/** 三单匹配结果 */
export interface MatchResult {
  po_id: string
  receipt_id: string
  invoice_id: string
  match_score: number
  match_status: 'matched' | 'partial' | 'mismatched'
  summary: string
  discrepancies: DiscrepancyItem[]
  action_suggestions: string[]
}

/** 匹配摘要 */
export interface MatchSummary {
  total_dimensions: number
  matched_dimensions: number
  mismatched_dimensions: number
  critical_count: number
  warning_count: number
  info_count: number
  overall_score: number
}
```

---

## 7. 与后端 API 对接契约

### 7.1 后端 API 列表（Phase 05 锁定）

前端仅对接以下 API，不可新增：

| 方法 | 路径 | 认证 | 说明 | 前端 api 文件 |
|------|------|------|------|-------------|
| POST | `/api/v1/auth/login` | 否 | 用户登录 | auth.ts |
| POST | `/api/v1/auth/refresh` | 否 | 刷新 Token | auth.ts |
| POST | `/api/v1/auth/logout` | 是 | 用户登出 | auth.ts |
| GET | `/api/v1/auth/me` | 是 | 获取当前用户信息 | auth.ts |
| POST | `/api/v1/chat/stream` | 是 | SSE 流式对话 | chat.ts |
| GET | `/api/v1/chat/history` | 是 | 查询对话历史 | chat.ts |
| POST | `/api/v1/documents/upload` | 是 | 文件上传 | document.ts |
| GET | `/api/v1/suppliers` | 是 | 供应商列表 | supplier.ts |
| POST | `/api/v1/suppliers/evaluate` | 是 | 供应商评估 | supplier.ts |
| GET | `/api/v1/health` | 否 | 健康检查 | - |

### 7.2 请求/响应格式约定

```typescript
// 所有 API 函数统一返回解包后的 data
// Axios 响应拦截器已完成: { code: 0, message: "success", data: {...} } → data

// 正确示例
const response = await loginApi({ username: 'admin', password: '123456' })
// response 类型为 LoginResponse（已解包）

// 错误处理
try {
  const data = await someApi()
} catch (error) {
  // error.message 为后端返回的 message 字段
  // error.code 可通过 error.response.data.code 获取
}
```

---

## 8. 全局设计约束

### 8.1 布局规范

| 区域 | 规范 |
|------|------|
| 整体布局 | 左侧边栏（260px）+ 右侧内容区（flex: 1），最小宽度 1024px |
| 登录页 | 居中卡片（420px 宽），渐变背景 |
| 对话区 | 消息列表占满剩余高度，输入框固定在底部 |
| 侧边栏 | 顶部项目 Logo，中部会话列表（滚动），底部用户信息 |
| 业务卡片 | 嵌入在 assistant 消息气泡中，最大宽度 720px |

### 8.2 颜色体系（CSS 变量）

```scss
// frontend/src/styles/variables.scss

// ===== 主色系 =====
$color-primary: #409EFF;
$color-primary-light: #66B1FF;
$color-primary-dark: #337ECC;

// ===== 功能色 =====
$color-success: #67C23A;
$color-warning: #E6A23C;
$color-danger: #F56C6C;
$color-info: #909399;

// ===== 中性色 =====
$color-text-primary: #303133;
$color-text-regular: #606266;
$color-text-secondary: #909399;
$color-text-placeholder: #C0C4CC;

$color-border: #DCDFE6;
$color-border-light: #E4E7ED;
$color-border-lighter: #EBEEF5;

$color-bg: #F5F7FA;
$color-bg-white: #FFFFFF;
$color-bg-dark: #2C3E50;

// ===== 间距 =====
$spacing-xs: 4px;
$spacing-sm: 8px;
$spacing-md: 16px;
$spacing-lg: 24px;
$spacing-xl: 32px;
$spacing-xxl: 48px;

// ===== 字号 =====
$font-size-xs: 12px;
$font-size-sm: 13px;
$font-size-base: 14px;
$font-size-md: 16px;
$font-size-lg: 18px;
$font-size-xl: 20px;
$font-size-xxl: 24px;

// ===== 圆角 =====
$border-radius-sm: 4px;
$border-radius-base: 6px;
$border-radius-lg: 8px;
$border-radius-xl: 12px;

// ===== 阴影 =====
$shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.08);
$shadow-base: 0 2px 8px rgba(0, 0, 0, 0.10);
$shadow-lg: 0 4px 16px rgba(0, 0, 0, 0.12);

// ===== 侧边栏 =====
$sidebar-width: 260px;
$sidebar-bg: #304156;
$sidebar-text: #BFCBD9;
$sidebar-active-text: #409EFF;

// ===== Header =====
$header-height: 56px;
$header-bg: #FFFFFF;

// ===== 动画 =====
$transition-fast: 0.15s ease;
$transition-base: 0.25s ease;
$transition-slow: 0.4s ease;
```

### 8.3 响应式断点

| 断点 | 宽度 | 适配策略 |
|------|------|---------|
| Desktop | ≥ 1280px | 完整布局 |
| Laptop | 1024px - 1279px | 缩小侧边栏至 64px（仅图标） |
| Tablet | < 1024px | 隐藏侧边栏，顶部导航，不支持 |

### 8.4 无障碍规范

| 要求 | 实现方式 |
|------|---------|
| 键盘导航 | Tab 键在输入框、按钮、列表间切换 |
| 焦点指示 | Element Plus 默认 focus-visible 样式 |
| 表单标签 | 所有输入框关联 label 元素 |
| ARIA | 自定义组件添加 aria-label 属性 |
| 颜色对比度 | 文本与背景对比度 ≥ 4.5:1 |

---

## 9. 构建与部署

### 9.1 构建产物

```text
frontend/dist/
├── index.html
├── assets/
│   ├── css/
│   │   ├── element-plus.{hash}.css
│   │   └── app.{hash}.css
│   └── js/
│       ├── vue-vendor.{hash}.js
│       ├── element-plus.{hash}.js
│       └── app.{hash}.js
└── favicon.ico
```

### 9.2 构建命令

```bash
# 开发
npm run dev          # Vite 开发服务器，端口 5173

# 构建
npm run build        # TypeScript 检查 + Vite 构建
npm run preview      # 预览构建产物

# 代码检查
npm run lint         # ESLint 检查
npm run format       # Prettier 格式化
```

### 9.3 Nginx 部署配置（生产环境）

前端构建产物部署在 Nginx，所有 `/api/` 请求反向代理到 FastAPI：

```nginx
# docker/nginx/nginx.conf（片段，完整配置在 Phase 07）

server {
    listen 80;
    server_name localhost;

    # 前端静态文件
    root /usr/share/nginx/html;
    index index.html;

    # SPA 路由：所有非 /api 请求回退到 index.html
    location / {
        try_files $uri $uri/ /index.html;
    }

    # API 反向代理
    location /api/ {
        proxy_pass http://backend:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;

        # SSE 支持
        proxy_set_header Connection '';
        proxy_buffering off;
        proxy_cache off;
        chunked_transfer_encoding on;
    }
}
```

---

## 10. 开发流程

### 10.1 本地开发启动顺序

```bash
# 1. 启动后端（MySQL + Redis 需已运行）
cd backend
python main.py                    # FastAPI 在 127.0.0.1:8000

# 2. 启动前端
cd frontend
npm install
npm run dev                       # Vite 在 localhost:5173

# 3. 浏览器访问 http://localhost:5173
# Vite 代理自动将 /api 请求转发到 127.0.0.1:8000
```

### 10.2 开发约束

| 约束 | 说明 |
|------|------|
| 组件开发 | 先在 `views/` 开发页面，再抽取通用组件到 `components/` |
| API 开发 | 必须先定义 `types/` 中的类型，再实现 `api/` 中的函数 |
| Store 开发 | 必须先定义 State 类型，再实现 Store |
| 样式开发 | 优先使用 Element Plus 组件，仅必要时自定义 SCSS |
| 提交规范 | 遵循 Phase 08 将定义的 Git 工作流 |

---

## 11. 前端入口文件

### 11.1 main.ts

```typescript
// frontend/src/main.ts

import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'
import 'element-plus/dist/index.css'

import App from './App.vue'
import router from './router'
import { setupErrorHandler } from './utils/error-handler'

// 全局样式
import './styles/reset.scss'
import './styles/global.scss'
import './styles/element-overrides.scss'

const app = createApp(App)

// Pinia
const pinia = createPinia()
app.use(pinia)

// Vue Router
app.use(router)

// Element Plus（中文）
app.use(ElementPlus, { locale: zhCn })

// 全局错误处理
setupErrorHandler(app)

app.mount('#app')
```

### 11.2 App.vue

```vue
<!-- frontend/src/App.vue -->

<template>
  <router-view v-slot="{ Component }">
    <transition name="fade" mode="out-in">
      <component :is="Component" />
    </transition>
  </router-view>
</template>

<script setup lang="ts">
// 根组件仅负责路由视图切换，无业务逻辑
</script>

<style lang="scss">
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
```

---

## 12. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，基于 Phase 05 最终范围的前端架构总览 |
