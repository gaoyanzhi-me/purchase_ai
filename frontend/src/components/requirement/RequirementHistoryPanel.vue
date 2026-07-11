<template>
  <div class="req-history-panel">
    <div class="panel-new">
      <el-button type="primary" class="new-btn" @click="$emit('new-analysis')">
        <el-icon><Plus /></el-icon>
        <span>新建分析</span>
      </el-button>
    </div>
    <div class="section-header">
      <span>历史分析</span>
      <el-button text size="small" @click="$emit('refresh')" :loading="loading">
        <el-icon><Refresh /></el-icon>
      </el-button>
    </div>
    <el-scrollbar class="history-scroll">
      <div v-if="pagedItems.length === 0 && !loading" class="history-empty">
        暂无历史记录
      </div>
      <div
        v-for="item in pagedItems"
        :key="item.session_id"
        :class="['history-item', { active: currentSessionId === item.session_id }]"
        @click="$emit('select-item', item)"
      >
        <div class="item-info">
          <div class="item-title">{{ item.title || '需求分析' }}</div>
        </div>
        <div class="item-meta">
          <el-tag
            :type="item.locked ? 'success' : 'warning'"
            size="small"
            effect="plain"
            class="status-tag"
          >
            {{ item.locked ? '已完成' : '进行中' }}
          </el-tag>
          <div class="item-bottom">
            <span class="item-time">{{ formatTime(item.updated_at) }}</span>
            <el-button
              text
              size="small"
              class="item-delete"
              @click.stop="$emit('delete-item', item.session_id)"
            >
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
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
import type { HistoryPanelItem } from '@/stores/requirement'

const props = defineProps<{
  items: HistoryPanelItem[]
  currentSessionId: string
  loading?: boolean
}>()

defineEmits<{
  'new-analysis': []
  'select-item': [item: HistoryPanelItem]
  'delete-item': [sessionId: string]
  'refresh': []
}>()

const PAGE_SIZE = 8
const currentPage = ref(1)

// items 变化时重置页码
watch(() => props.items.length, () => {
  currentPage.value = 1
})

const totalPages = computed(() => Math.ceil(props.items.length / PAGE_SIZE))

const pagedItems = computed(() => {
  const start = (currentPage.value - 1) * PAGE_SIZE
  return props.items.slice(start, start + PAGE_SIZE)
})

function formatTime(iso: string): string {
  if (!iso) return ''
  const d = new Date(iso)
  const now = new Date()
  const diffMs = now.getTime() - d.getTime()
  const diffMin = Math.floor(diffMs / 60000)
  if (diffMin < 1) return '刚刚'
  if (diffMin < 60) return `${diffMin}分钟前`
  const diffHour = Math.floor(diffMin / 60)
  if (diffHour < 24) return `${diffHour}小时前`
  const diffDay = Math.floor(diffHour / 24)
  if (diffDay < 7) return `${diffDay}天前`
  return d.toLocaleDateString('zh-CN')
}
</script>

<style scoped lang="scss">
.req-history-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.panel-new {
  padding: 16px;
  flex-shrink: 0;

  .new-btn {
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

.history-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 0 8px;
}

.history-empty {
  text-align: center;
  padding: 32px 16px;
  color: #9ca3af;
  font-size: 13px;
}

.history-item {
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

    .item-delete {
      opacity: 1;
    }
  }

  &.active {
    background: #E7EBEB;

    .item-title {
      color: #0F3B3E;
    }
  }
}

.item-info {
  flex: 1;
  min-width: 0;

  .item-title {
    font-size: 14px;
    font-weight: 500;
    color: #374151;
    line-height: 1.4;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.item-meta {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
  flex-shrink: 0;

  .status-tag {
    font-size: 11px;
  }

  .item-bottom {
    display: flex;
    align-items: center;
    gap: 4px;
  }

  .item-time {
    font-size: 11px;
    color: #9ca3af;
  }

  .item-delete {
    opacity: 0;
    padding: 2px;
    color: #9ca3af;
    transition: all 0.15s;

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
