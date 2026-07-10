<template>
  <div class="chat-container">
    <div class="chat-header">
      <h2>AI 采购助手</h2>
      <el-button text @click="clearMessages" :icon="Delete">清空对话</el-button>
    </div>

    <div class="chat-messages" ref="messagesRef">
      <div v-if="messages.length === 0" class="chat-empty">
        <el-empty description="开始与 AI 采购助手对话" />
      </div>

      <div
        v-for="(msg, index) in messages"
        :key="index"
        :class="['message-item', msg.role]"
      >
        <div class="message-avatar">
          <el-avatar :icon="msg.role === 'user' ? User : ChatDotSquare" :size="36" />
        </div>
        <div class="message-content">
          <div class="message-bubble">
            <div v-if="msg.content">{{ msg.content }}</div>
            <div v-if="index === messages.length - 1 && isStreaming" class="streaming-indicator">
              <span class="cursor">|</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="chat-input">
      <el-input
        v-model="inputMessage"
        type="textarea"
        :rows="3"
        placeholder="请输入您的采购问题..."
        :disabled="loading"
        @keydown.enter.prevent="sendMessage"
      />
      <el-button
        type="primary"
        :loading="loading"
        @click="sendMessage"
        class="send-button"
      >
        {{ loading ? '思考中...' : '发送' }}
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import { User, ChatDotSquare, Delete } from '@element-plus/icons-vue'
import { useSSE } from '@/composables/useSSE'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const { isStreaming, content, error, startStream } = useSSE()

interface Message {
  role: 'user' | 'assistant'
  content: string
}

const messages = ref<Message[]>([])
const inputMessage = ref('')
const loading = ref(false)
const assistantMessageIndex = ref(-1)
const messagesRef = ref<HTMLElement>()

// Watch the SSE content and sync to the assistant message
watch(content, (newContent) => {
  if (assistantMessageIndex.value >= 0) {
    messages.value[assistantMessageIndex.value].content = newContent
  }
})

// Watch streaming state to finalize the message
watch(isStreaming, (streaming) => {
  if (!streaming) {
    loading.value = false
    assistantMessageIndex.value = -1
    scrollToBottom()
  }
})

// Watch SSE error
watch(error, (err) => {
  if (err && assistantMessageIndex.value >= 0) {
    messages.value[assistantMessageIndex.value].content = `错误: ${err}`
    loading.value = false
    assistantMessageIndex.value = -1
  }
})

function scrollToBottom() {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight
    }
  })
}

function clearMessages() {
  messages.value = []
}

async function sendMessage() {
  const text = inputMessage.value.trim()
  if (!text || loading.value) return

  inputMessage.value = ''
  messages.value.push({ role: 'user', content: text })
  messages.value.push({ role: 'assistant', content: '' })
  assistantMessageIndex.value = messages.value.length - 1

  loading.value = true
  scrollToBottom()

  try {
    await startStream(
      '/api/v1/chat/stream',
      { message: text },
      authStore.accessToken
    )
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : '请求失败'
    if (assistantMessageIndex.value >= 0) {
      messages.value[assistantMessageIndex.value].content = `请求失败: ${message}`
    }
    loading.value = false
    assistantMessageIndex.value = -1
    scrollToBottom()
  }
}
</script>

<style scoped lang="scss">
.chat-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #f5f7fa;
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;

  h2 {
    margin: 0;
    font-size: 18px;
    color: #303133;
  }
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

.chat-empty {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100%;
}

.message-item {
  display: flex;
  margin-bottom: 20px;
  gap: 12px;

  &.assistant {
    .message-bubble {
      background: #fff;
      border: 1px solid #e4e7ed;
    }
  }

  &.user {
    flex-direction: row-reverse;

    .message-bubble {
      background: #409eff;
      color: #fff;
    }
  }
}

.message-content {
  max-width: 70%;
}

.message-bubble {
  padding: 12px 16px;
  border-radius: 8px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.streaming-indicator {
  display: inline;
}

.cursor {
  animation: blink 1s infinite;
}

@keyframes blink {
  0%, 50% { opacity: 1; }
  51%, 100% { opacity: 0; }
}

.chat-input {
  display: flex;
  gap: 12px;
  padding: 16px 24px;
  background: #fff;
  border-top: 1px solid #e4e7ed;

  .el-textarea {
    flex: 1;
  }

  .send-button {
    align-self: flex-end;
    min-width: 100px;
  }
}
</style>
