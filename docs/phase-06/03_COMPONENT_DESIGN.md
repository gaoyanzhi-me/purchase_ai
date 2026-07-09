# 03 组件设计

> **文档版本:** v1.0
>
> **所属阶段:** Phase 06 — Frontend
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 06 01_FRONTEND_ARCHITECTURE.md / Phase 06 02_PAGE_DESIGN.md
>
> **冻结原则:** 本文档定义的组件树、组件接口（Props/Emits/Slots）、渲染逻辑为最终版本。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增组件（本文档未定义的组件不得创建）。
严禁修改组件 Props 名称和类型。
严禁修改组件 Emits 事件名称和参数。
严禁删除组件的 Loading / Error / Empty 状态处理。
严禁在组件中直接调用 API （必须通过 emit 或 inject 触发）。
严禁在组件中使用 Options API（必须 Composition API + <script setup>）。
严禁组件之间直接引用（必须通过父组件传递 Props）。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台全部组件的完整设计，包括：

- 布局组件（3 个）
- 对话组件（7 个）
- 业务展示组件（11 个，分为需求/供应商/三单匹配三组）
- 通用组件（5 个）
- 每个组件的 Props / Emits / Slots / 状态设计
- 组件交互 Mermaid 图
- TypeScript 类型定义

---

## 2. 组件全景图

```
components/
├── layout/                         # 布局组件
│   ├── AppLayout.vue               # 主布局容器
│   ├── AppHeader.vue               # 顶部导航栏
│   └── AppSidebar.vue              # 侧边栏
│
├── chat/                           # 对话组件
│   ├── ChatContainer.vue           # 对话容器
│   ├── ChatMessage.vue             # 消息列表项
│   ├── ChatInput.vue               # 输入区域
│   ├── MessageBubble.vue           # 消息气泡渲染
│   ├── StreamingText.vue           # 流式文本渲染
│   ├── ToolCallCard.vue            # MCP Tool 调用卡片
│   └── GraphNodeCard.vue           # Graph Node 状态卡片
│
├── business/                       # 业务展示组件
│   ├── requirement/
│   │   ├── RequirementResult.vue   # 需求澄清结果容器
│   │   ├── ClarificationList.vue   # 澄清问题清单
│   │   ├── BudgetCard.vue          # 预算状态卡片
│   │   └── StockOverview.vue       # 库存概览
│   ├── supplier/
│   │   ├── SupplierResult.vue      # 供应商评估结果容器
│   │   ├── ScoreCard.vue           # 六维度评分卡片
│   │   ├── ScoreRadar.vue          # 评分雷达图（SVG）
│   │   ├── SupplierRankTable.vue   # 供应商排序表
│   │   └── RiskAlertList.vue       # 风险预警清单
│   └── threewaymatch/
│       ├── MatchResult.vue         # 三单匹配结果容器
│       ├── MatchSummary.vue        # 匹配摘要卡片
│       ├── DiscrepancyTable.vue    # 差异明细表
│       └── MatchScoreGauge.vue     # 匹配得分仪表盘（SVG）
│
└── common/                         # 通用组件
    ├── LoadingState.vue            # 加载态
    ├── ErrorState.vue              # 错误态
    ├── EmptyState.vue              # 空数据态
    ├── FileUploader.vue            # 文件上传
    └── MarkdownRenderer.vue        # Markdown 渲染
```

---

## 3. 布局组件

### 3.1 AppLayout.vue

**职责:** 主布局容器，组合 Header + Sidebar + 内容区。

```mermaid
graph TD
    AppLayout["AppLayout<br/>主布局容器"] --> Header["AppHeader<br/>顶部导航栏"]
    AppLayout --> Body["el-container<br/>主体区域"]
    Body --> Sidebar["AppSidebar<br/>侧边栏"]
    Body --> Main["el-main<br/>内容区"]
    Main --> Slot["&lt;slot /&gt;<br/>页面内容"]
    Header --> Slot2["&lt;slot name='header-extra' /&gt;<br/>顶栏扩展"]
```

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| - | - | - | - | 无外部 Props，通过 Store 获取状态 |

| Slots | 说明 |
|-------|------|
| `default` | 主内容区（ChatView 页面内容） |
| `header-extra` | 顶栏右侧扩展区域（预留） |

| 状态 | 表现 |
|------|------|
| 侧边栏展开 | 默认状态，宽度 260px |
| 侧边栏收起（窗口 < 1024px） | 宽度 64px，仅显示图标 |

```vue
<!-- frontend/src/components/layout/AppLayout.vue -->

<template>
  <el-container class="app-layout">
    <AppHeader />
    <el-container class="app-body">
      <AppSidebar />
      <el-main class="app-main">
        <slot />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import AppHeader from './AppHeader.vue'
import AppSidebar from './AppSidebar.vue'
</script>

<style scoped lang="scss">
.app-layout {
  height: 100vh;
  flex-direction: column;
}
.app-body {
  flex: 1;
  overflow: hidden;
}
.app-main {
  padding: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
</style>
```

---

### 3.2 AppHeader.vue

**职责:** 顶部导航栏，展示项目 Logo 和用户菜单。

| 状态来源 | 字段 | 说明 |
|---------|------|------|
| authStore | `user` | 当前登录用户信息 |

| Emits | 参数 | 说明 |
|-------|------|------|
| - | - | 通过 authStore.clearAuth() + router.push 处理登出 |

| 状态 | 表现 |
|------|------|
| 正常 | 左：Logo + 标题 | 右：用户头像 + 用户名 + 下拉菜单 |
| 下拉菜单展开 | 「用户信息」「登出」两个菜单项 |

---

### 3.3 AppSidebar.vue

**职责:** 侧边栏，展示会话列表和新建对话按钮。

| 状态来源 | 字段 | 说明 |
|---------|------|------|
| chatStore | `sessions` | 会话列表 |
| chatStore | `currentSessionId` | 当前活跃会话 |
| chatStore | `isLoadingSessions` | 会话列表加载状态 |

| Emits | 参数 | 说明 |
|-------|------|------|
| `new-chat` | 无 | 触发新建对话 |
| `select-session` | `sessionId: string` | 触发切换会话 |
| `delete-session` | `sessionId: string` | 触发删除会话 |

| 状态 | 表现 |
|------|------|
| 加载中 | 侧边栏显示 5 个会话项骨架屏 |
| 空列表 | 「暂无对话记录」空状态 |
| 有数据 | 会话列表滚动展示，当前会话高亮 |
| 加载失败 | 「加载失败」+ 重试按钮 |

---

## 4. 对话组件

### 4.1 ChatContainer.vue

**职责:** 对话区域容器，管理消息列表和输入区域。

```mermaid
graph TD
    CC["ChatContainer<br/>对话容器"] --> ML["MessageList<br/>消息列表 (el-scrollbar)"]
    CC --> CI["ChatInput<br/>输入区域"]
    ML --> CM1["ChatMessage<br/>消息项 (v-for)"]
    ML --> LS["LoadingState<br/>(isLoadingHistory)"]
    ML --> ES1["EmptyState<br/>(messages.length === 0)"]
    CM1 --> MB["MessageBubble<br/>消息气泡"]
```

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| - | - | - | - | 无外部 Props，通过 chatStore 获取全部状态 |

| 状态 | 表现 |
|------|------|
| 加载历史 | 消息列表顶部 LoadingState |
| 消息为空 | 对话区中央 EmptyState |
| 有消息 | 消息列表（自动滚动到底部） |
| 流式中 | 最后一条消息实时更新，滚动跟随 |

---

### 4.2 ChatMessage.vue

**职责:** 单条消息渲染，根据 role 分发到不同气泡样式。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `message` | `ChatMessage` | 是 | - | 消息对象 |
| `isStreaming` | `boolean` | 否 | `false` | 是否为当前流式消息 |

| 状态（message.role） | 表现 |
|---------------------|------|
| `user` | 右侧蓝色气泡，显示纯文本 |
| `assistant` | 左侧白色气泡，Markdown 渲染 + 可能含业务卡片 |
| `system` | 居中灰色小字，系统通知 |
| `tool` | 左侧灰色卡片，ToolCallCard |

---

### 4.3 ChatInput.vue

**职责:** 输入区域，包含文本输入框、文件上传按钮和发送按钮。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `disabled` | `boolean` | 否 | `false` | 是否禁用（流式中禁用） |
| `showFileUpload` | `boolean` | 否 | `false` | 是否显示文件上传按钮 |
| `placeholder` | `string` | 否 | `'请输入采购需求...'` | 输入框占位文案 |

| Emits | 参数 | 说明 |
|-------|------|------|
| `send` | `{ message: string, attachments: string[] }` | 发送消息 |
| `file-uploaded` | `fileUrl: string` | 文件上传完成 |

| 状态 | 表现 |
|------|------|
| 正常 | 输入框可编辑，发送按钮可用 |
| 流式中 | 输入框禁用，发送按钮灰色 |
| 输入为空 | 发送按钮禁用 |
| Shift+Enter | 换行 |
| Enter（单独） | 发送消息 |
| 文件已选 | 输入框上方显示文件标签 |

---

### 4.4 MessageBubble.vue

**职责:** 消息气泡容器，处理不同角色的样式和内容分发。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `role` | `MessageRole` | 是 | - | 消息角色 |
| `content` | `string` | 是 | - | 消息文本内容 |
| `timestamp` | `number` | 是 | - | 时间戳 |
| `isStreaming` | `boolean` | 否 | `false` | 是否流式 |

| Slots | 说明 |
|-------|------|
| `default` | 消息内容主体（MarkdownRenderer 或 StreamingText） |
| `footer` | 消息底部卡片区域（业务卡片） |

```mermaid
graph TD
    MB["MessageBubble<br/>消息气泡"] --> MD["MarkdownRenderer<br/>文本渲染 (非流式)"]
    MB --> ST["StreamingText<br/>流式渲染 (isStreaming)"]
    MB --> SLOT["<slot name='footer'/><br/>业务卡片区域"]
```

---

### 4.5 StreamingText.vue

**职责:** 流式文本逐字渲染，支持 Markdown 实时解析。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `text` | `string` | 是 | - | 当前流式文本内容 |
| `speed` | `number` | 否 | `30` | 渲染速度（ms/字符），实际由 SSE 控制 |

| 状态 | 表现 |
|------|------|
| 接收中 | 文本末尾闪烁光标（CSS animation） |
| 完成 | 光标消失，完整 Markdown 渲染 |

**实现要点:**
- 不自行控制速度，SSE 推送多少显示多少
- 使用 `markdown-it` 实时渲染，对不完整的 Markdown 语法做容错
- 光标使用 CSS `@keyframes blink` 实现闪烁效果

---

### 4.6 ToolCallCard.vue

**职责:** 展示 MCP Tool 调用过程和结果。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `toolCall` | `ToolCallInfo` | 是 | - | Tool 调用信息 |

| 状态（toolCall.status） | 表现 |
|------------------------|------|
| `running` | 灰色卡片 + 旋转 spinner + Tool 名称 + 「执行中...」 |
| `completed` | 绿色卡片 + 对勾图标 + Tool 名称 + 「已完成」 |
| `error` | 红色卡片 + 叉号图标 + Tool 名称 + 错误信息 |

```vue
<!-- frontend/src/components/chat/ToolCallCard.vue 关键结构 -->

<template>
  <div class="tool-call-card" :class="`status-${toolCall.status}`">
    <div class="tool-header">
      <el-icon v-if="toolCall.status === 'running'" class="is-loading">
        <Loading />
      </el-icon>
      <el-icon v-else-if="toolCall.status === 'completed'">
        <CircleCheck />
      </el-icon>
      <el-icon v-else>
        <CircleClose />
      </el-icon>
      <span class="tool-name">{{ toolCall.tool }}</span>
      <el-tag size="small">{{ statusText }}</el-tag>
    </div>
    <div v-if="toolCall.result" class="tool-result">
      <pre>{{ JSON.stringify(toolCall.result, null, 2) }}</pre>
    </div>
  </div>
</template>
```

---

### 4.7 GraphNodeCard.vue

**职责:** 展示 LangGraph Node 执行状态。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `graphNode` | `GraphNodeInfo` | 是 | - | Node 执行信息 |

| 状态（graphNode.status） | 表现 |
|--------------------------|------|
| `started` | 小标签：「{{ node }} 执行中...」 |
| `completed` | 小标签：「{{ node }} 完成」+ 对勾 |
| `error` | 小标签：「{{ node }} 失败」+ 叉号 |

---

## 5. 业务展示组件

### 5.1 需求澄清组件组

#### 5.1.1 RequirementResult.vue

**职责:** 需求澄清结果容器，组合所有子组件。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `loading` | `boolean` | 是 | - | 加载状态 |
| `error` | `string \| null` | 是 | - | 错误消息 |
| `isEmpty` | `boolean` | 是 | - | 是否空数据 |
| `data` | `RequirementResult \| null` | 是 | - | 需求分析结果 |

```mermaid
graph TD
    RR["RequirementResult<br/>结果容器"] --> LS1["LoadingState<br/>(loading)"]
    RR --> ES1["ErrorState<br/>(error)"]
    RR --> EM1["EmptyState<br/>(isEmpty)"]
    RR --> CARD["el-card (data)"]
    CARD --> CL["ClarificationList<br/>澄清清单"]
    CARD --> SO["StockOverview<br/>库存概览"]
    CARD --> BC["BudgetCard<br/>预算卡片"]
```

#### 5.1.2 ClarificationList.vue

**职责:** 展示澄清问题清单。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `items` | `ClarificationItem[]` | 是 | - | 澄清问题列表 |

| 状态 | 表现 |
|------|------|
| 有数据 | 列表展示，每项含字段名、问题、重要程度标签 |
| 空数组 | 「✅ 需求描述已足够清晰，无需补充信息」 |

#### 5.1.3 BudgetCard.vue

**职责:** 展示预算使用情况。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `budget` | `BudgetStatus` | 是 | - | 预算数据 |

| 状态（budget.status） | 表现 |
|----------------------|------|
| `available` | 绿色标签「预算充足」 |
| `insufficient` | 橙色标签「预算不足」+ 差额提示 |
| `exceeded` | 红色标签「预算超支」+ 超支金额 |

#### 5.1.4 StockOverview.vue

**职责:** 展示库存状态概览。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `stocks` | `StockOverview[]` | 是 | - | 库存数据列表 |

| 状态（item.status） | 表现 |
|---------------------|------|
| `sufficient` | 绿色标签「库存充足」 |
| `low` | 橙色标签「库存偏低」 |
| `critical` | 红色标签「库存告急」 |

---

### 5.2 供应商评估组件组

#### 5.2.1 SupplierResult.vue

**职责:** 供应商评估结果容器，支持多供应商 Tab 切换。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `loading` | `boolean` | 是 | - | 加载状态 |
| `error` | `string \| null` | 是 | - | 错误消息 |
| `isEmpty` | `boolean` | 是 | - | 是否空数据 |
| `evaluations` | `SupplierEvaluation[]` | 是 | - | 评估结果列表 |
| `recommendation` | `string` | 是 | - | 推荐建议文本 |

```mermaid
graph TD
    SR["SupplierResult<br/>结果容器"] --> LS2["LoadingState<br/>(loading)"]
    SR --> ES2["ErrorState<br/>(error)"]
    SR --> EM2["EmptyState<br/>(isEmpty)"]
    SR --> TABS["el-tabs (data)"]
    TABS --> TAB1["el-tab-pane<br/>供应商1"]
    TAB1 --> SC["ScoreCard<br/>评分卡片"]
    TAB1 --> RL["RiskAlertList<br/>风险清单"]
    TABS --> TAB2["el-tab-pane<br/>供应商2"]
    TABS --> TAB3["el-tab-pane<br/>供应商3"]
    SR --> RT["SupplierRankTable<br/>综合排序表"]
    SR --> REC["推荐建议<br/>MarkdownRenderer"]
```

| 状态 | 表现 |
|------|------|
| 单供应商 | 不显示排序表，直接展示评分卡片 + 风险 + 建议 |
| 多供应商 | 排序表在上，Tab 详情在下 |
| 无建议 | 不渲染推荐建议区域 |

#### 5.2.2 ScoreCard.vue

**职责:** 展示单个供应商的六维度评分。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `supplierName` | `string` | 是 | - | 供应商名称 |
| `totalScore` | `number` | 是 | - | 综合得分（0-100） |
| `dimensions` | `ScoreDimension[]` | 是 | - | 六维度评分详情 |

**关键渲染逻辑:**
```typescript
// 得分颜色映射
function getScoreColor(score: number): string {
  if (score >= 80) return '#67C23A'   // 绿色：优秀
  if (score >= 60) return '#E6A23C'   // 橙色：一般
  return '#F56C6C'                     // 红色：差
}

// 等级映射
function getScoreLevel(score: number): string {
  if (score >= 90) return 'A 级'
  if (score >= 80) return 'B 级'
  if (score >= 60) return 'C 级'
  return 'D 级'
}
```

#### 5.2.3 ScoreRadar.vue

**职责:** 纯 SVG 六维度雷达图，无外部图表库依赖。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `dimensions` | `ScoreDimension[]` | 是 | - | 六维度数据 |
| `size` | `number` | 否 | `200` | SVG 画布大小（px） |

**实现要点:**
- 使用 SVG `<polygon>` 绘制雷达图
- 六边形每个顶点按角度计算坐标（60° 间隔）
- 每维度按 `score / max_score` 计算半径比例
- 数据多边形填充半透明主色

#### 5.2.4 SupplierRankTable.vue

**职责:** 供应商综合排序表格。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `items` | `SupplierRankItem[]` | 是 | - | 排序数据 |

| 状态 | 表现 |
|------|------|
| 单条数据 | 仍然显示表格（保持一致性） |
| 空数组 | 不渲染（父组件处理） |

**表格列定义:**

| 列名 | 宽度 | 渲染方式 |
|------|------|---------|
| 排名 | 60px | el-tag，前三名金色/银色/铜色 |
| 供应商名称 | 180px | 文本 |
| 综合得分 | 100px | 进度条 + 数字 |
| 价格得分 | 80px | 数字 + 颜色标记 |
| 交付得分 | 80px | 数字 + 颜色标记 |
| 质量得分 | 80px | 数字 + 颜色标记 |
| 操作 | 80px | 「详情」按钮 → emit('view-detail', supplierId) |

#### 5.2.5 RiskAlertList.vue

**职责:** 风险预警清单。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `risks` | `RiskItem[]` | 是 | - | 风险项列表 |

| 状态 | 表现 |
|------|------|
| 有风险 | 列表展示，每项含级别标签 + 描述 + 影响说明 |
| 无风险 | 「✅ 该供应商未发现明显风险项」 |

---

### 5.3 三单匹配组件组

#### 5.3.1 MatchResult.vue

**职责:** 三单匹配结果容器。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `loading` | `boolean` | 是 | - | 加载状态 |
| `error` | `string \| null` | 是 | - | 错误消息 |
| `isEmpty` | `boolean` | 是 | - | 是否空数据 |
| `data` | `MatchResult \| null` | 是 | - | 匹配结果 |

```mermaid
graph TD
    MR["MatchResult<br/>结果容器"] --> LS3["LoadingState<br/>(loading)"]
    MR --> ES3["ErrorState<br/>(error)"]
    MR --> EM3["EmptyState<br/>(isEmpty)"]
    MR --> MS["MatchSummary<br/>匹配摘要 (data)"]
    MR --> DT["DiscrepancyTable<br/>差异明细"]
    MR --> INFO["三单来源信息<br/>el-descriptions"]
    MR --> SUGGEST["处理建议<br/>el-timeline"]
```

#### 5.3.2 MatchSummary.vue

**职责:** 匹配摘要卡片，展示总体匹配情况。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `summary` | `MatchSummary` | 是 | - | 匹配摘要数据 |
| `status` | `'matched' \| 'partial' \| 'mismatched'` | 是 | - | 匹配状态 |

| 状态（status） | 表现 |
|---------------|------|
| `matched` | 绿色主题，大号对勾，显示「三单匹配通过」 |
| `partial` | 橙色主题，警告图标，显示「发现 N 处差异」 |
| `mismatched` | 红色主题，叉号图标，显示「三单严重不匹配」 |

#### 5.3.3 DiscrepancyTable.vue

**职责:** 差异明细表格。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `discrepancies` | `DiscrepancyItem[]` | 是 | - | 差异项列表 |

| 状态 | 表现 |
|------|------|
| 有差异 | el-table 展示，差异级别用颜色区分 |
| 无差异 | 「✅ 未发现任何差异，三单信息完全一致」 |

**表格列定义:**

| 列名 | 宽度 | 渲染方式 |
|------|------|---------|
| 级别 | 80px | el-tag（critical=红 / warning=橙 / info=蓝） |
| 维度 | 80px | 文本（数量/金额/物料/日期） |
| 差异描述 | 200px | 文本 |
| PO 值 | 120px | 文本（如有差异则红色高亮） |
| 入库单值 | 120px | 文本 |
| 发票值 | 120px | 文本 |
| 处理建议 | 200px | 文本 |

#### 5.3.4 MatchScoreGauge.vue

**职责:** 纯 SVG 环形仪表盘，展示匹配得分。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `score` | `number` | 是 | - | 匹配得分（0-100） |
| `size` | `number` | 否 | `120` | SVG 画布大小 |

**实现要点:**
- SVG `<circle>` 环形进度条
- `stroke-dasharray` 控制进度
- 得分颜色：≥90 绿 / ≥70 橙 / <70 红
- 中心显示大号数字分数

---

## 6. 通用组件

### 6.1 LoadingState.vue

**职责:** 统一加载态组件，支持骨架屏和 Spinner 两种模式。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `mode` | `'skeleton' \| 'spinner'` | 否 | `'skeleton'` | 加载模式 |
| `text` | `string` | 否 | `'加载中...'` | 加载提示文案（spinner 模式） |
| `rows` | `number` | 否 | `3` | 骨架屏行数（skeleton 模式） |
| `animated` | `boolean` | 否 | `true` | 是否动画 |

```vue
<template>
  <div v-if="mode === 'skeleton'" class="loading-skeleton">
    <el-skeleton :rows="rows" :animated="animated" />
  </div>
  <div v-else class="loading-spinner">
    <el-icon class="is-loading"><Loading /></el-icon>
    <span>{{ text }}</span>
  </div>
</template>
```

### 6.2 ErrorState.vue

**职责:** 统一错误态组件。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `message` | `string` | 是 | - | 错误消息 |
| `showRetry` | `boolean` | 否 | `true` | 是否显示重试按钮 |
| `retryText` | `string` | 否 | `'重试'` | 重试按钮文案 |

| Emits | 参数 | 说明 |
|-------|------|------|
| `retry` | 无 | 点击重试按钮 |

```vue
<template>
  <div class="error-state">
    <el-result icon="error" :title="message">
      <template #extra v-if="showRetry">
        <el-button type="primary" @click="$emit('retry')">
          {{ retryText }}
        </el-button>
      </template>
    </el-result>
  </div>
</template>
```

### 6.3 EmptyState.vue

**职责:** 统一空数据态组件。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `description` | `string` | 是 | - | 空数据提示文案 |
| `image` | `string` | 否 | `'data'` | Element Plus 内置空状态图片名 |

```vue
<template>
  <div class="empty-state">
    <el-empty :description="description" :image="image" />
  </div>
</template>
```

### 6.4 FileUploader.vue

**职责:** 文件上传组件，支持拖拽和点击上传。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `accept` | `string` | 否 | `'.pdf,.jpg,.jpeg,.png'` | 允许的文件类型 |
| `maxSize` | `number` | 否 | `20 * 1024 * 1024` | 最大文件大小（byte） |
| `disabled` | `boolean` | 否 | `false` | 是否禁用 |

| Emits | 参数 | 说明 |
|-------|------|------|
| `upload-success` | `fileUrl: string` | 上传成功 |
| `upload-error` | `error: Error` | 上传失败 |
| `file-removed` | 无 | 移除已选文件 |

```mermaid
stateDiagram-v2
    [*] --> Idle: 初始状态
    Idle --> Dragover: 拖入文件
    Dragover --> Idle: 拖出文件
    Dragover --> Selected: 释放文件
    Idle --> Selected: 点击选择文件
    Selected --> Validating: 校验文件
    Validating --> Selected: 校验失败（类型/大小）
    Validating --> Uploading: 校验通过
    Uploading --> Done: 上传成功
    Uploading --> Error: 上传失败
    Done --> Idle: 移除文件
    Error --> Uploading: 点击重试
    Error --> Idle: 移除文件
```

**校验规则（前端拦截，不发送请求）:**
1. 文件类型：MIME type 必须匹配 accept
2. 文件大小：不超过 maxSize
3. 文件数量：单文件上传（替换模式）

### 6.5 MarkdownRenderer.vue

**职责:** Markdown 文本渲染，支持代码高亮和表格。

| Props | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|--------|------|
| `content` | `string` | 是 | - | Markdown 文本 |
| `enableHighlight` | `boolean` | 否 | `true` | 是否启用代码高亮 |

**实现方案:**
- 使用 `markdown-it` 解析 Markdown 为 HTML
- 表格：Element Plus 样式覆盖，统一 el-table 视觉风格
- 代码块：使用 `highlight.js` 做语法高亮
- XSS 防护：`markdown-it` 默认不解析 HTML 标签

```typescript
// 初始化 markdown-it 实例
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'

const md = new MarkdownIt({
  html: false,           // 禁用 HTML 标签，防 XSS
  breaks: true,          // 换行符转 <br>
  linkify: true,         // 自动识别链接
  highlight(code: string, lang: string): string {
    if (lang && hljs.getLanguage(lang)) {
      return hljs.highlight(code, { language: lang }).value
    }
    return hljs.highlightAuto(code).value
  },
})
```

---

## 7. 组件通信规范

### 7.1 通信方式选择

```
父 → 子: Props（单向数据流）
子 → 父: Emits（事件冒泡）
跨层级: Pinia Store（全局状态）
无直接关系: 不通过 eventBus（禁止使用 mitt / provide/inject 用于业务数据）
```

### 7.2 禁止的通信方式

```
严禁使用 $parent / $children / $refs 直接操作子组件数据
严禁使用 EventBus（mitt 等）
严禁在兄弟组件间直接传递数据
严禁使用 provide/inject 传递业务状态（仅用于主题等全局配置）
```

### 7.3 完整组件交互图

```mermaid
graph TD
    subgraph "ChatView 页面"
        CV[ChatView.vue]
    end

    subgraph "Store 层"
        AS[useAuthStore]
        CS[useChatStore]
        APS[useAppStore]
    end

    subgraph "布局组件"
        AL[AppLayout]
        AH[AppHeader]
        ASB[AppSidebar]
    end

    subgraph "对话组件"
        CC[ChatContainer]
        CM[ChatMessage]
        CI[ChatInput]
        MB[MessageBubble]
        ST[StreamingText]
        TC[ToolCallCard]
        GN[GraphNodeCard]
    end

    subgraph "业务组件"
        RR[RequirementResult]
        SR[SupplierResult]
        MR[MatchResult]
    end

    subgraph "通用组件"
        LS[LoadingState]
        ES[ErrorState]
        EMS[EmptyState]
        FU[FileUploader]
        MDR[MarkdownRenderer]
    end

    CV --> AL
    CV --> AS
    CV --> CS
    CV --> APS

    CV -->|Props| CC
    CC -->|Props| CM
    CC -->|Props| CI
    CM -->|Props| MB
    MB -->|Props| ST
    MB -->|Props| TC
    MB -->|Props| GN
    MB -->|Props| RR
    MB -->|Props| SR
    MB -->|Props| MR
    CI -->|Props| FU

    RR -->|Props| LS
    RR -->|Props| ES
    RR -->|Props| EMS
    SR -->|Props| LS
    SR -->|Props| ES
    SR -->|Props| EMS
    MR -->|Props| LS
    MR -->|Props| ES
    MR -->|Props| EMS

    ST -->|Props| MDR
    MB -->|Props| MDR

    CI -->|Emit: send| CV
    FU -->|Emit: upload-success| CI
    ES -->|Emit: retry| CV
```

---

## 8. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，26 个组件完整设计 |
