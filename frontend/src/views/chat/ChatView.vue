<template>
  <div class="chat-view">
    <!-- 消息区 -->
    <div class="chat-messages" ref="messagesRef">
      <!-- 最近记忆上下文 -->
      <div v-if="recentMemories.length > 0" class="memory-context">
        <div class="memory-header">
          <el-icon :size="14"><Clock /></el-icon>
          <span>最近对话</span>
        </div>
        <div class="memory-list">
          <div
            v-for="(mem, idx) in recentMemories"
            :key="mem.session_id || idx"
            class="memory-item"
          >
            <span class="memory-dot" />
            <span class="memory-summary">{{ mem.summary }}</span>
          </div>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-if="messages.length === 0 && !isStreaming" class="chat-empty">
        <div class="empty-icon">
          <svg viewBox="0 0 28 28" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="14" cy="14" r="11" stroke-width="1.5"/>
            <path d="M9 18c0 0 2-2.5 5-2.5s5 2.5 5 2.5"/>
            <circle cx="10" cy="11" r="1.2" fill="currentColor" stroke="none"/>
            <circle cx="18" cy="11" r="1.2" fill="currentColor" stroke="none"/>
            <path d="M14 8v4l2 1" stroke-width="1.2"/>
          </svg>
        </div>
        <div class="empty-title">采购智能 AI Agent</div>
        <div class="empty-desc">AI 驱动的采购助手，支持需求分析、供应商评估和三单匹配</div>
        <div class="empty-suggestions">
          <div
            v-for="sg in suggestions"
            :key="sg.text"
            class="suggestion-item"
            @click="sendQuickMessage(sg.text)"
          >
            <el-icon :size="14"><component :is="sg.icon" /></el-icon>
            <span>{{ sg.label }}</span>
          </div>
        </div>
      </div>

      <!-- 消息列表 -->
      <template v-for="(msg, index) in messages" :key="msg.id || index">
        <MessageBubble
          :role="msg.role"
          :content="msg.content"
          :timestamp="msg.timestamp"
          :is-streaming="index === messages.length - 1 && msg.role === 'assistant' && isStreaming"
          :error-message="index === messages.length - 1 && msg.role === 'assistant' && sseError ? sseError : undefined"
          :tool-calls="index === messages.length - 1 ? toolCalls : []"
          :show-meta="true"
          @retry="retryLastMessage"
        />
      </template>

      <div ref="bottomRef" />
    </div>

    <!-- 输入区 -->
    <ChatInput
      :disabled="false"
      :is-sending="isStreaming"
      @send="handleSend"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { Document, UserFilled, Files, Clock } from '@element-plus/icons-vue'
import MessageBubble from '@/components/chat/MessageBubble.vue'
import ChatInput from '@/components/chat/ChatInput.vue'
import { useSSE } from '@/composables/useSSE'
import { useAuthStore } from '@/stores/auth'
import { useChatStore } from '@/stores/chat'
import type { ChatMessage, ToolCallInfo, RecentMemory } from '@/types/chat'
import { getMessagesApi } from '@/api/message'
import { updateSessionCategoryApi } from '@/api/session'

const router = useRouter()
const authStore = useAuthStore()
const chatStore = useChatStore()
const { isStreaming, content, error: sseError, startStream, on: onSSE, abort: abortSSE } = useSSE()

// 意图跳转相关
const INTENT_ROUTE_MAP: Record<string, { path: string; label: string; autoExecute: boolean }> = {
  'requirement': { path: '/requirement', label: '需求分析', autoExecute: true },
  'supplier': { path: '/supplier', label: '供应商评估', autoExecute: true },
  'three_way_match': { path: '/match', label: '三单匹配', autoExecute: false },
}
let isRedirecting = false

const messagesRef = ref<HTMLElement>()
const bottomRef = ref<HTMLElement>()

const messages = ref<ChatMessage[]>([])
const toolCalls = ref<ToolCallInfo[]>([])
const recentMemories = ref<RecentMemory[]>([])
let lastAssistantIdx = -1
let lastUserMessage = ''
let isSending = false // 发送中标记，防止创建会话时触发 loadHistory

// 注册 SSE 事件处理
onSSE('memory_context', (data: Record<string, unknown>) => {
  if (data.memories && Array.isArray(data.memories)) {
    recentMemories.value = data.memories as RecentMemory[]
  }
})

onSSE('session', (data: Record<string, unknown>) => {
  if (data.session_id) {
    // 仅更新 session ID，不触发 loadHistory（避免覆盖当前流式消息）
    chatStore.currentSessionId = data.session_id as string
  }
})

onSSE('intent', (data: Record<string, unknown>) => {
  const intent = data.intent as string
  const confidence = data.confidence as number || 0

  if (intent) {
    chatStore.currentIntent = intent as any

    // 检查是否需要跳转到对应页面
    const routeInfo = INTENT_ROUTE_MAP[intent]
    if (routeInfo && confidence >= 0.6) {
      isRedirecting = true

      // 中断当前流
      abortSSE()

      // 更新最后一条 assistant 消息为跳转提示
      if (lastAssistantIdx >= 0 && messages.value[lastAssistantIdx]) {
        messages.value[lastAssistantIdx].content = `检测到「${routeInfo.label}」意图，正在跳转到对应页面...`
      }

      // 获取当前会话 ID 并更新会话类型
      const currentSid = chatStore.currentSessionId
      const categoryMap: Record<string, string> = {
        '/requirement': 'requirement',
        '/supplier': 'supplier',
        '/match': 'match',
      }
      const targetCategory = categoryMap[routeInfo.path] || 'chat'

      // 更新会话分类（等待完成后再跳转，确保标签正确显示）
      const updateAndRedirect = async () => {
        if (currentSid && targetCategory !== 'chat') {
          try {
            await updateSessionCategoryApi(currentSid, targetCategory)
          } catch (err) {
            console.error('更新会话分类失败:', err)
          }
        }

        // 跳转
        if (routeInfo.autoExecute && lastUserMessage) {
          // 需求分析和供应商评估：携带用户输入和会话 ID，自动执行
          router.push({
            path: routeInfo.path,
            query: {
              input: lastUserMessage,
              session_id: currentSid,
              skip_save_user_msg: 'true',
            },
          })
        } else {
          // 三单匹配：只跳转，不自动执行
          router.push(routeInfo.path)
        }
      }
      updateAndRedirect()
    }
  }
})

onSSE('tool_call', (data: Record<string, unknown>) => {
  toolCalls.value.push({
    tool: data.tool as string || 'unknown',
    params: (data.params as Record<string, unknown>) || {},
    status: 'running',
  })
})

onSSE('tool_result', (data: Record<string, unknown>) => {
  if (toolCalls.value.length > 0) {
    const last = toolCalls.value[toolCalls.value.length - 1]
    last.result = data.result as Record<string, unknown>
    last.status = 'completed'
  }
})

onSSE('structured_data', (data: Record<string, unknown>) => {
  // 保存结构化结果到当前 assistant 消息
  if (lastAssistantIdx >= 0 && messages.value[lastAssistantIdx]) {
    messages.value[lastAssistantIdx].result_data = data
  }
})

const suggestions = [
  { icon: 'Document', label: '帮我分析采购办公电脑的需求', text: '我需要采购 50 台办公电脑，预算 30 万，要求下个月到货' },
  { icon: 'UserFilled', label: '帮我评估一批供应商', text: '帮我评估打印机供应商的综合能力' },
  { icon: 'Files', label: '帮我做三单匹配', text: '我需要核对一笔采购订单的发票和入库单' },
]

function scrollToBottom() {
  nextTick(() => {
    bottomRef.value?.scrollIntoView({ behavior: 'smooth' })
  })
}

// 监听流式内容变化，实时更新 assistant 消息
watch(content, (newContent) => {
  if (lastAssistantIdx >= 0 && messages.value[lastAssistantIdx]) {
    messages.value[lastAssistantIdx].content = newContent
  }
  scrollToBottom()
})

// 流式结束
watch(isStreaming, (streaming) => {
  if (!streaming) {
    // 如果正在跳转，不保存消息
    if (isRedirecting) {
      isRedirecting = false
      lastAssistantIdx = -1
      toolCalls.value = []
      return
    }

    // 保存 AI 回复到后端
    if (lastAssistantIdx >= 0 && messages.value[lastAssistantIdx]) {
      const assistantMsg = messages.value[lastAssistantIdx]
      if (assistantMsg.content) {
        chatStore.saveAssistantMessage(assistantMsg.content, assistantMsg.result_data)
      }
    }
    lastAssistantIdx = -1
    toolCalls.value = []
    scrollToBottom()

    // 流式结束后刷新会话列表
    refreshSessionList()
  }
})

// 错误处理
watch(sseError, (err) => {
  if (err && lastAssistantIdx >= 0 && messages.value[lastAssistantIdx]) {
    messages.value[lastAssistantIdx].content = ''
  }
})

async function refreshSessionList() {
  await chatStore.loadSessionsByCategory()
}

// 切换会话时加载历史消息（发送中或流式输出中不加载）
watch(() => chatStore.currentSessionId, async (newId, oldId) => {
  if (isStreaming.value || isSending) return
  if (newId && newId !== oldId) {
    await loadHistory(newId)
  }
  if (!newId) {
    messages.value = []
    recentMemories.value = []
  }
})

async function loadHistory(sessionId: string) {
  try {
    const res = await getMessagesApi(sessionId, 1, 200)
    messages.value = res.items.map(item => ({
      id: String(item.id),
      role: item.role as 'user' | 'assistant',
      content: item.content || '',
      timestamp: new Date(item.created_at).getTime() || Date.now(),
      result_data: item.result_data,
    }))
    scrollToBottom()
  } catch {
    // 如果加载历史失败，保持空消息
    messages.value = []
  }
}

function sendQuickMessage(text: string) {
  handleSend(text, [])
}

async function handleSend(message: string, fileIds: string[]) {
  if (isStreaming.value) return

  isSending = true

  // 开始对话后收起记忆卡片
  recentMemories.value = []

  const msgText = message
  lastUserMessage = msgText

  const userMsg: ChatMessage = {
    id: Date.now().toString(36),
    role: 'user',
    content: msgText,
    timestamp: Date.now(),
  }
  messages.value.push(userMsg)

  const assistantMsg: ChatMessage = {
    id: (Date.now() + 1).toString(36),
    role: 'assistant',
    content: '',
    timestamp: Date.now(),
  }
  messages.value.push(assistantMsg)
  lastAssistantIdx = messages.value.length - 1

  scrollToBottom()

  // 确保有 session
  let sessionId = chatStore.currentSessionId
  if (!sessionId) {
    const newSessionId = await chatStore.createSessionWithCategory(
      chatStore.currentCategory || 'chat',
      msgText.substring(0, 50)
    )
    sessionId = newSessionId || ''
    if (sessionId) {
      refreshSessionList()
    }
  }

  // 保存用户消息到后端
  if (sessionId) {
    chatStore.saveUserMessage(msgText)
  }

  try {
    await startStream(
      '/api/v1/chat/stream',
      {
        message: msgText,
        session_id: sessionId,
      },
      authStore.accessToken
    )
  } catch (err: any) {
    if (lastAssistantIdx >= 0 && messages.value[lastAssistantIdx]) {
      messages.value[lastAssistantIdx].content = `请求失败: ${err.message || '未知错误'}`
    }
    lastAssistantIdx = -1
  } finally {
    isSending = false
  }
}

function retryLastMessage() {
  if (messages.value.length < 2) return

  // 移除最后一条空的 assistant 消息
  const lastMsg = messages.value[messages.value.length - 1]
  if (lastMsg && lastMsg.role === 'assistant' && !lastMsg.content) {
    messages.value.pop()
  }

  // 重新发送
  if (lastUserMessage) {
    handleSend(lastUserMessage, [])
  }
}

// 组件挂载时，如果有 session 则加载历史
onMounted(async () => {
  if (chatStore.currentSessionId) {
    await loadHistory(chatStore.currentSessionId)
  }
})

onUnmounted(() => {
  abortSSE()
})
</script>

<style scoped lang="scss">
.chat-view {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px 32px;
  display: flex;
  flex-direction: column;
}

.chat-empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 40px;

  .empty-icon {
    width: 64px; height: 64px;
    border-radius: 16px;
    background: linear-gradient(135deg, #E7EBEB, #CFD7D8);
    color: #0F3B3E;
    display: flex; align-items: center; justify-content: center;
    margin-bottom: 4px;
  }

  .empty-title {
    font-size: 20px;
    font-weight: 700;
    color: #0F3B3E;
  }

  .empty-desc {
    font-size: 14px;
    color: #6b7280;
    margin-bottom: 12px;
  }
}

.empty-suggestions {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 360px;

  .suggestion-item {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 14px;
    background: #fff;
    border: 1px solid #e5e7eb;
    border-radius: 10px;
    cursor: pointer;
    transition: all 0.15s;
    font-size: 13px;
    color: #374151;

    &:hover {
      border-color: #0F3B3E;
      background: #E7EBEB;
      color: #0F3B3E;
    }
  }
}

.memory-context {
  margin-bottom: 20px;
  padding: 14px 16px;
  background: #E7EBEB;
  border: 1px solid #CFD7D8;
  border-radius: 10px;
  max-width: 640px;
  align-self: center;
  width: 100%;

  .memory-header {
    display: flex;
    align-items: center;
    gap: 6px;
    color: #0F3B3E;
    font-size: 12px;
    font-weight: 600;
    margin-bottom: 10px;
  }

  .memory-list {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .memory-item {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    font-size: 13px;
    color: #4b5563;
    line-height: 1.5;
  }

  .memory-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #B7C7C8;
    margin-top: 7px;
    flex-shrink: 0;
  }

  .memory-summary {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}
</style>
