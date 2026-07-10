<template>
  <div :class="['tool-call-card', `status-${toolCall.status}`]">
    <div class="tool-header" @click="expanded = !expanded">
      <div class="tool-left">
        <el-icon :class="['tool-icon', `icon-${toolCall.status}`]">
          <Loading v-if="toolCall.status === 'running'" class="spinning" />
          <CircleCheck v-else-if="toolCall.status === 'completed'" />
          <CircleClose v-else />
        </el-icon>
        <span class="tool-name">{{ displayName }}</span>
      </div>
      <el-icon class="expand-icon" :class="{ rotated: expanded }">
        <ArrowDown />
      </el-icon>
    </div>
    <div v-if="expanded" class="tool-body">
      <div v-if="Object.keys(toolCall.params).length > 0" class="tool-section">
        <div class="section-title">调用参数</div>
        <pre class="tool-json">{{ formatJson(toolCall.params) }}</pre>
      </div>
      <div v-if="toolCall.result" class="tool-section">
        <div class="section-title">返回结果</div>
        <pre class="tool-json">{{ formatJson(toolCall.result) }}</pre>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { Loading, CircleCheck, CircleClose, ArrowDown } from '@element-plus/icons-vue'
import type { ToolCallInfo } from '@/types/chat'

const props = defineProps<{
  toolCall: ToolCallInfo
}>()

const expanded = ref(false)

const displayName = computed(() => {
  const nameMap: Record<string, string> = {
    'query_stock': '查询库存',
    'query_budget': '查询预算',
    'query_supplier': '查询供应商',
    'evaluate_supplier': '供应商评估',
    'rank_suppliers': '供应商排名',
    'get_purchase_order': '获取采购订单',
    'parse_document': '文档解析',
    'match_compare': '三单比对',
    'generate_report': '生成报告',
  }
  return nameMap[props.toolCall.tool] || props.toolCall.tool
})

function formatJson(obj: Record<string, unknown>): string {
  try {
    return JSON.stringify(obj, null, 2)
  } catch {
    return String(obj)
  }
}
</script>

<style scoped lang="scss">
.tool-call-card {
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  overflow: hidden;
  font-size: 13px;

  &.status-running {
    border-color: #CFD7D8;
    background: #E7EBEB;
  }

  &.status-error {
    border-color: #fca5a5;
    background: #fef2f2;
  }
}

.tool-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  cursor: pointer;
  user-select: none;
  transition: background 0.15s;

  &:hover {
    background: rgba(0, 0, 0, 0.02);
  }
}

.tool-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.tool-icon {
  font-size: 16px;

  &.icon-running { color: #0F3B3E; }
  &.icon-completed { color: #10b981; }
  &.icon-error { color: #ef4444; }
}

.spinning {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.tool-name {
  font-weight: 500;
  color: #374151;
}

.expand-icon {
  font-size: 14px;
  color: #9ca3af;
  transition: transform 0.2s;

  &.rotated {
    transform: rotate(180deg);
  }
}

.tool-body {
  padding: 0 12px 12px;
  border-top: 1px solid #f3f4f6;
}

.tool-section {
  margin-top: 10px;
}

.section-title {
  font-size: 11px;
  font-weight: 600;
  color: #6b7280;
  text-transform: uppercase;
  margin-bottom: 4px;
}

.tool-json {
  background: #1e293b;
  color: #e2e8f0;
  padding: 10px 12px;
  border-radius: 6px;
  font-size: 12px;
  line-height: 1.5;
  overflow-x: auto;
  max-height: 200px;
  overflow-y: auto;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
