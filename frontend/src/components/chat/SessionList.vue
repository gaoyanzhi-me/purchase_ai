<template>
  <div class="session-list">
    <div class="session-new">
      <el-button type="primary" class="new-chat-btn" @click="$emit('new-session')">
        <el-icon><Plus /></el-icon>
        <span>新建对话</span>
      </el-button>
    </div>
    <div class="section-header">
      <span>会话历史</span>
      <el-button text size="small" @click="$emit('refresh')" :loading="loading">
        <el-icon><Refresh /></el-icon>
      </el-button>
    </div>
    <el-scrollbar class="session-scroll">
      <div v-if="sessions.length === 0 && !loading" class="session-empty">
        暂无会话记录
      </div>
      <div
        v-for="session in sessions"
        :key="session.session_id"
        :class="['session-item', { active: currentSessionId === session.session_id }]"
        @click="$emit('select-session', session.session_id)"
      >
        <div class="session-info">
          <div class="session-title">{{ session.title || '新对话' }}</div>
          <div class="session-preview">{{ session.last_message || '暂无消息' }}</div>
        </div>
        <div class="session-meta">
          <span class="session-time">{{ formatDate(session.last_active_at || session.last_message_at || session.created_at || '') }}</span>
          <el-button
            text
            size="small"
            class="session-delete"
            @click.stop="$emit('delete-session', session.session_id)"
          >
            <el-icon><Delete /></el-icon>
          </el-button>
        </div>
      </div>
    </el-scrollbar>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { Plus, Refresh, Delete } from '@element-plus/icons-vue'
import type { ChatSession } from '@/types/chat'

defineProps<{
  sessions: ChatSession[]
  currentSessionId: string
  loading?: boolean
}>()

const emit = defineEmits<{
  'new-session': []
  'select-session': [sessionId: string]
  'delete-session': [sessionId: string]
  'refresh': []
}>()

function formatDate(dateStr: string): string {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  const now = new Date()
  const diffMs = now.getTime() - date.getTime()
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24))

  if (diffDays === 0) {
    const hours = date.getHours().toString().padStart(2, '0')
    const minutes = date.getMinutes().toString().padStart(2, '0')
    return `${hours}:${minutes}`
  } else if (diffDays === 1) {
    return '昨天'
  } else if (diffDays < 7) {
    const weekDays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    return weekDays[date.getDay()]
  } else {
    const month = (date.getMonth() + 1).toString()
    const day = date.getDate().toString()
    return `${month}月${day}日`
  }
}

onMounted(() => {
  emit('refresh')
})
</script>

<style scoped lang="scss">
.session-list {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.session-new {
  padding: 16px;
  flex-shrink: 0;

  .new-chat-btn {
    width: 100%;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    font-weight: 500;
  }
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px 8px;
  font-size: 12px;
  font-weight: 600;
  color: #9ca3af;
}

.session-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 0 8px;
}

.session-empty {
  text-align: center;
  padding: 32px 16px;
  color: #9ca3af;
  font-size: 13px;
}

.session-item {
  padding: 10px 14px;
  border-radius: 8px;
  margin-bottom: 2px;
  cursor: pointer;
  transition: background 0.15s;
  display: flex;
  justify-content: space-between;
  align-items: center;

  &:hover {
    background: #f3f4f6;

    .session-delete {
      opacity: 1;
    }
  }

  &.active {
    background: #E7EBEB;

    .session-title {
      color: #0F3B3E;
    }
  }
}

.session-info {
  flex: 1;
  min-width: 0;

  .session-title {
    font-size: 14px;
    font-weight: 500;
    color: #374151;
    line-height: 1.4;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .session-preview {
    font-size: 12px;
    color: #9ca3af;
    margin-top: 2px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.session-meta {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
  flex-shrink: 0;

  .session-time {
    font-size: 11px;
    color: #9ca3af;
  }

  .session-delete {
    opacity: 0;
    padding: 2px;
    color: #9ca3af;
    transition: opacity 0.15s;

    &:hover {
      color: #ef4444;
    }
  }
}
</style>
