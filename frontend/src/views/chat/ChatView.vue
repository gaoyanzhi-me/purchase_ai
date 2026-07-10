<template>
  <AppLayout>
    <div class="chat-container">
      <div class="chat-messages" ref="messagesRef">
        <div v-if="messages.length === 0" class="chat-empty">
          <div class="empty-icon">AI</div>
          <div class="empty-title">欢迎使用采购智能 AI Agent</div>
          <div class="empty-desc">请输入您的采购需求，例如：帮我评估一批供应商</div>
        </div>

        <div
          v-for="(msg, index) in messages"
          :key="index"
          :class="['message-item', msg.role]"
        >
          <div class="message-avatar">
            <div v-if="msg.role === 'user'" class="avatar-user">
              <el-icon><User /></el-icon>
            </div>
            <div v-else class="avatar-assistant">AI</div>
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
        <el-button text class="attach-button" :icon="Paperclip">附件</el-button>
        <el-input
          v-model="inputMessage"
          type="textarea"
          :rows="2"
          placeholder="请输入采购需求..."
          :disabled="loading"
          @keydown.enter.prevent="sendMessage"
          class="message-textarea"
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
  </AppLayout>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import { User, Paperclip } from '@element-plus/icons-vue'
import AppLayout from '@/components/layout/AppLayout.vue'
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
  background: #f9f9f9;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px 32px;
}

.chat-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  gap: 12px;

  .empty-icon {
    width: 64px;
    height: 64px;
    border-radius: 50%;
    background: #eff6ff;
    color: #014db2;
    font-size: 22px;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .empty-title {
    font-size: 18px;
    font-weight: 600;
    color: #0a1628;
  }

  .empty-desc {
    font-size: 14px;
    color: #6b7280;
  }
}

.message-item {
  display: flex;
  margin-bottom: 20px;
  gap: 12px;

  &.assistant {
    .message-bubble {
      background: #fff;
      border: 1px solid #e5e7eb;
      color: #0a1628;
    }
  }

  &.user {
    flex-direction: row-reverse;

    .message-bubble {
      background: #014db2;
      color: #fff;
    }
  }
}

.message-avatar {
  flex-shrink: 0;

  .avatar-user {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: #014db2;
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .avatar-assistant {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: #eff6ff;
    color: #014db2;
    font-size: 12px;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
  }
}

.message-content {
  max-width: 70%;
}

.message-bubble {
  padding: 12px 16px;
  border-radius: 16px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  font-size: 14px;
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
  align-items: center;
  gap: 12px;
  padding: 16px 24px;
  background: #fff;
  border-top: 1px solid #e5e7eb;

  .message-textarea {
    flex: 1;

    :deep(.el-textarea__inner) {
      background: #f9f9f9;
      border-color: #e5e7eb;
      border-radius: 8px;
      resize: none;

      &:focus {
        border-color: #014db2;
      }
    }
  }

  .attach-button {
    color: #6b7280;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    height: 44px;
  }

  .send-button {
    height: 44px;
    min-width: 80px;
    border-radius: 8px;
  }
}
</style>
