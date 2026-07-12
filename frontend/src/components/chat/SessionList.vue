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
    <!-- 分类标签过滤 -->
    <div v-if="showCategoryFilter" class="category-tabs">
      <span
        v-for="tab in categoryTabs"
        :key="tab.value"
        :class="['category-tab', { active: activeCategory === tab.value }]"
        @click="$emit('filter-category', tab.value)"
      >{{ tab.label }}</span>
    </div>
    <el-scrollbar class="session-scroll">
      <div v-if="pagedSessions.length === 0 && !loading" class="session-empty">
        暂无会话记录
      </div>
      <div
        v-for="session in pagedSessions"
        :key="session.session_id"
        :class="['session-item', { active: currentSessionId === session.session_id }]"
        @click="$emit('select-session', session.session_id)"
      >
        <div class="session-info">
          <div class="session-title">
            <el-tag
              v-if="showCategoryFilter && session.category && session.category !== 'chat'"
              :type="categoryTagType(session.category)"
              size="small"
              effect="plain"
              class="category-badge"
            >{{ categoryLabel(session.category) }}</el-tag>
            {{ session.title || '新对话' }}
          </div>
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
    <!-- 分页 -->
    <div v-if="totalPages > 1" class="pagination-bar">
      <el-button text size="small" :disabled="currentPage <= 1" @click="currentPage--">
        <el-icon><ArrowLeft /></el-icon>
      </el-button>
      <span class="page-info">{{ currentPage }} / {{ totalPages }}</span>
      <el-button text size="small" :disabled="currentPage >= totalPages" @click="currentPage++">
        <el-icon><ArrowRight /></el-icon>
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { Plus, Refresh, Delete, ArrowLeft, ArrowRight } from '@element-plus/icons-vue'
import type { ChatSession } from '@/types/chat'

const props = defineProps<{
  sessions: ChatSession[]
  currentSessionId: string
  loading?: boolean
  showCategoryFilter?: boolean
  activeCategory?: string
}>()

const emit = defineEmits<{
  'new-session': []
  'select-session': [sessionId: string]
  'delete-session': [sessionId: string]
  'refresh': []
  'filter-category': [category: string]
}>()

const PAGE_SIZE = 8
const currentPage = ref(1)

// sessions 变化时重置页码
watch(() => props.sessions.length, () => {
  currentPage.value = 1
})

const totalPages = computed(() => Math.ceil(props.sessions.length / PAGE_SIZE))

const pagedSessions = computed(() => {
  const start = (currentPage.value - 1) * PAGE_SIZE
  return props.sessions.slice(start, start + PAGE_SIZE)
})

const categoryTabs = [
  { value: '', label: '全部' },
  { value: 'chat', label: '普通对话' },
  { value: 'requirement', label: '需求分析' },
  { value: 'supplier', label: '供应商评估' },
  { value: 'match', label: '三单匹配' },
]

const categoryMap: Record<string, string> = {
  chat: '普通对话',
  requirement: '需求分析',
  supplier: '供应商评估',
  match: '三单匹配',
}

function categoryLabel(category: string): string {
  return categoryMap[category] || category
}

function categoryTagType(category: string): string {
  const typeMap: Record<string, string> = {
    requirement: 'primary',
    supplier: 'success',
    match: 'warning',
  }
  return typeMap[category] || 'info'
}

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

// 分类切换时重置页码
watch(() => props.activeCategory, () => {
  currentPage.value = 1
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

.category-tabs {
  display: flex;
  gap: 4px;
  padding: 0 12px 10px;
  flex-wrap: wrap;

  .category-tab {
    font-size: 11px;
    padding: 3px 8px;
    border-radius: 10px;
    cursor: pointer;
    color: #6b7280;
    background: #f3f4f6;
    transition: all 0.15s;
    white-space: nowrap;

    &:hover {
      background: #e5e7eb;
      color: #374151;
    }

    &.active {
      background: #0F3B3E;
      color: #fff;
    }
  }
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
  transition: all 0.15s;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-left: 3px solid transparent;

  &:hover {
    background: #f3f4f6;

    .session-delete {
      opacity: 1;
    }
  }

  &.active {
    background: #E7EBEB;
    border-left: 3px solid #0F3B3E;
    padding-left: 11px;

    .session-title {
      color: #0F3B3E;
      font-weight: 600;
    }

    .session-preview {
      color: #4b5563;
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
    display: flex;
    align-items: center;
    gap: 4px;

    .category-badge {
      flex-shrink: 0;
      font-size: 10px;
      height: 18px;
      line-height: 16px;
      padding: 0 5px;
    }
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

.pagination-bar {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 8px 16px;
  border-top: 1px solid #f3f4f6;
  flex-shrink: 0;

  .page-info {
    font-size: 12px;
    color: #9ca3af;
    min-width: 40px;
    text-align: center;
  }
}
</style>
