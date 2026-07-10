<template>
  <AppLayout>
    <div class="chat-view">
      <!-- 消息区 -->
      <div class="chat-messages" ref="messagesRef">
        <div v-if="messages.length === 0" class="chat-empty">
          <div class="empty-icon">
            <el-icon :size="28"><ChatDotSquare /></el-icon>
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

        <MessageBubble
          v-for="(msg, index) in messages"
          :key="msg.id || index"
          :role="msg.role"
          :content="msg.content"
          :timestamp="msg.timestamp"
          :is-streaming="index === messages.length - 1 && msg.role === 'assistant' && isStreaming"
          :error-message="index === messages.length - 1 && msg.role === 'assistant' && sseError ? sseError : undefined"
          :tool-calls="index === messages.length - 1 ? toolCalls : []"
          :show-meta="true"
          @retry="retryLastMessage"
        />

        <div ref="bottomRef" />
      </div>

      <!-- 输入区 -->
      <ChatInput
        :disabled="false"
        :is-sending="isStreaming"
        @send="handleSend"
      />
    </div>
  </AppLayout>
</template>

<script setup lang="ts">
import { ref, watch, nextTick, onMounted } from 'vue'
import { ChatDotSquare, Document, UserFilled, Files } from '@element-plus/icons-vue'
import AppLayout from '@/components/layout/AppLayout.vue'
import MessageBubble from '@/components/chat/MessageBubble.vue'
import ChatInput from '@/components/chat/ChatInput.vue'
import { useSSE } from '@/composables/useSSE'
import { useAuthStore } from '@/stores/auth'
import { useChatStore } from '@/stores/chat'
import type { ChatMessage, ToolCallInfo } from '@/types/chat'
import { createSessionApi } from '@/api/session'

const authStore = useAuthStore()
const chatStore = useChatStore()
const { isStreaming, content, error: sseError, startStream } = useSSE()

const messagesRef = ref<HTMLElement>()
const bottomRef = ref<HTMLElement>()

const messages = ref<ChatMessage[]>([])
const toolCalls = ref<ToolCallInfo[]>([])
let lastAssistantIdx = -1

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

watch(content, (newContent) => {
  if (lastAssistantIdx >= 0) {
    messages.value[lastAssistantIdx].content = newContent
  }
  scrollToBottom()
})

watch(isStreaming, (streaming) => {
  if (!streaming) {
    lastAssistantIdx = -1
    toolCalls.value = []
    scrollToBottom()
  }
})

watch(sseError, (err) => {
  if (err && lastAssistantIdx >= 0) {
    messages.value[lastAssistantIdx].content = ''
  }
})

function sendQuickMessage(text: string) {
  handleSend(text, [])
}

async function handleSend(message: string, fileIds: string[]) {
  if (isStreaming.value) return

  const msgText = message || '请帮我分析上传的文件'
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

  // Ensure we have a session
  let sessionId = chatStore.currentSessionId
  if (!sessionId) {
    try {
      const res = await createSessionApi({ title: msgText.substring(0, 50) })
      sessionId = res.session_id
      chatStore.currentSessionId = sessionId
    } catch {
      sessionId = ''
    }
  }

  try {
    await startStream(
      '/api/v1/chat/stream',
      {
        message: msgText,
        session_id: sessionId,
        file_ids: fileIds,
      },
      authStore.accessToken
    )
  } catch (err: any) {
    if (lastAssistantIdx >= 0) {
      messages.value[lastAssistantIdx].content = `请求失败: ${err.message || '未知错误'}`
    }
    lastAssistantIdx = -1
  }
}

function retryLastMessage() {
  if (messages.value.length < 2) return
  const lastUserMsg = [...messages.value].reverse().find(m => m.role === 'user')
  if (lastUserMsg) {
    messages.value = messages.value.filter(m => m.role !== 'assistant' || m.content !== '')
    handleSend(lastUserMsg.content, [])
  }
}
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
    background: linear-gradient(135deg, #eff6ff, #dbeafe);
    color: #014db2;
    display: flex; align-items: center; justify-content: center;
    margin-bottom: 4px;
  }

  .empty-title {
    font-size: 20px;
    font-weight: 700;
    color: #0a1628;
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
      border-color: #014db2;
      background: #eff6ff;
      color: #014db2;
    }
  }
}
</style>
