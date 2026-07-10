<template>
  <div :class="['message-bubble-wrapper', role]">
    <div class="message-avatar">
      <div v-if="role === 'user'" class="avatar-user">
        <el-icon><User /></el-icon>
      </div>
      <div v-else class="avatar-assistant">AI</div>
    </div>
    <div class="message-body">
      <div class="message-meta" v-if="showMeta">
        <span class="meta-role">{{ role === 'user' ? '我' : '采购 AI Agent' }}</span>
        <span class="meta-time">{{ formatTime }}</span>
      </div>
      <div :class="['message-bubble', `bubble-${role}`]">
        <MarkdownRenderer v-if="content" :content="content" />
        <div v-if="isStreaming && !content" class="typing-indicator">
          <span></span><span></span><span></span>
        </div>
        <div v-if="isStreaming && content" class="streaming-cursor">|</div>
        <div v-if="errorMessage" class="message-error">
          <el-icon><WarningFilled /></el-icon>
          <span>{{ errorMessage }}</span>
          <el-button text type="primary" size="small" @click="$emit('retry')">重试</el-button>
        </div>
      </div>
      <div v-if="toolCalls && toolCalls.length > 0" class="tool-calls-section">
        <ToolCallCard
          v-for="tc in toolCalls"
          :key="tc.tool"
          :tool-call="tc"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { User, WarningFilled } from '@element-plus/icons-vue'
import MarkdownRenderer from '@/components/markdown/MarkdownRenderer.vue'
import ToolCallCard from './ToolCallCard.vue'
import type { ToolCallInfo } from '@/types/chat'

const props = withDefaults(defineProps<{
  role: 'user' | 'assistant' | 'system' | 'tool'
  content: string
  timestamp?: number
  isStreaming?: boolean
  errorMessage?: string
  toolCalls?: ToolCallInfo[]
  showMeta?: boolean
}>(), {
  isStreaming: false,
  showMeta: true,
  toolCalls: () => [],
})

defineEmits<{
  retry: []
}>()

const formatTime = computed(() => {
  if (!props.timestamp) return ''
  const date = new Date(props.timestamp)
  const hours = date.getHours().toString().padStart(2, '0')
  const minutes = date.getMinutes().toString().padStart(2, '0')
  return `${hours}:${minutes}`
})
</script>

<style scoped lang="scss">
.message-bubble-wrapper {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
  max-width: 85%;

  &.user {
    flex-direction: row-reverse;
    align-self: flex-end;
    margin-left: auto;

    .message-meta {
      justify-content: flex-end;
    }
  }
}

.message-avatar {
  flex-shrink: 0;

  .avatar-user {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: #014db2;
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 16px;
  }

  .avatar-assistant {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: linear-gradient(135deg, #eff6ff, #dbeafe);
    color: #014db2;
    font-size: 14px;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
  }
}

.message-body {
  flex: 1;
  min-width: 0;
}

.message-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
  padding: 0 4px;

  .meta-role {
    font-size: 12px;
    font-weight: 600;
    color: #6b7280;
  }

  .meta-time {
    font-size: 11px;
    color: #9ca3af;
  }
}

.message-bubble {
  padding: 14px 18px;
  border-radius: 16px;
  position: relative;

  &.bubble-user {
    background: #014db2;
    color: #fff;
    border-bottom-right-radius: 6px;

    :deep(.markdown-renderer) {
      color: #fff;
      h1, h2, h3, h4, h5, h6, strong { color: #fff; }
      a { color: #93c5fd; }
      code { background: rgba(255,255,255,0.15); color: #fff; }
      blockquote {
        background: rgba(255,255,255,0.1);
        border-left-color: rgba(255,255,255,0.4);
        color: #e2e8f0;
      }
    }
  }

  &.bubble-assistant {
    background: #fff;
    border: 1px solid #e5e7eb;
    border-bottom-left-radius: 6px;
    color: #0a1628;
  }

  &.bubble-system {
    background: #fefce8;
    border: 1px solid #fde68a;
    color: #92400e;
    font-size: 13px;
    text-align: center;
    border-radius: 10px;
    padding: 10px 16px;
  }
}

.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 4px 0;

  span {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #9ca3af;
    animation: typing 1.4s infinite ease-in-out;

    &:nth-child(2) { animation-delay: 0.2s; }
    &:nth-child(3) { animation-delay: 0.4s; }
  }
}

@keyframes typing {
  0%, 60%, 100% { transform: translateY(0); }
  30% { transform: translateY(-6px); }
}

.streaming-cursor {
  display: inline;
  animation: blink 1s infinite;
  color: #014db2;
  font-weight: 300;
}

@keyframes blink {
  0%, 50% { opacity: 1; }
  51%, 100% { opacity: 0; }
}

.message-error {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
  padding: 8px 12px;
  background: #fef2f2;
  border-radius: 8px;
  color: #dc2626;
  font-size: 13px;
}

.tool-calls-section {
  margin-top: 10px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
</style>
