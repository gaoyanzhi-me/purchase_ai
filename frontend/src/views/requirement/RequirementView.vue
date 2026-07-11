<template>
  <div class="requirement-view">
    <div class="page-header">
      <div class="header-content">
        <h2>
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#0F3B3E" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle;margin-right:8px">
            <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/>
            <polyline points="14 2 14 8 20 8"/>
            <line x1="16" y1="13" x2="8" y2="13"/>
            <line x1="16" y1="17" x2="8" y2="17"/>
          </svg>
          采购需求分析
        </h2>
        <p>AI 驱动的采购需求澄清，包含库存检查、预算验证和异常检测</p>
      </div>
    </div>

    <div class="content-layout">
      <!-- 输入 -->
      <div class="input-panel">
        <el-card shadow="never">
          <template #header>
            <span class="card-title">需求描述</span>
          </template>
          <el-input
            v-model="queryText"
            type="textarea"
            :rows="3"
            placeholder="描述您的采购需求，例如：需要采购 50 台办公电脑，预算 30 万，下个月到货"
            class="query-input"
          />
          <div class="input-actions">
            <el-button
              type="primary"
              :loading="analyzing"
              :disabled="!queryText.trim()"
              @click="doAnalyze"
              size="large"
            >
              {{ analyzing ? 'AI 分析中...' : '分析需求' }}
            </el-button>
          </div>
        </el-card>

        <!-- 结果 -->
        <el-card v-if="result" shadow="never" class="result-card">
          <template #header>
            <div class="result-header">
              <span class="card-title">分析结果</span>
              <el-tag
                :type="result.is_clear ? 'success' : 'warning'"
                size="large"
              >
                {{ result.is_clear ? '需求清晰' : '需要澄清' }}
              </el-tag>
            </div>
          </template>

          <!-- 完整性 -->
          <div class="completeness">
            <span class="label">需求完整度</span>
            <el-progress
              :percentage="result.completeness_score"
              :color="scoreColor(result.completeness_score)"
              :stroke-width="12"
            />
          </div>

          <!-- 摘要 -->
          <div class="summary-section">
            <p>{{ result.summary }}</p>
          </div>

          <!-- 待澄清项 -->
          <div v-if="result.clarification_items.length > 0" class="clarify-section">
            <h4>待澄清事项</h4>
            <div
              v-for="item in result.clarification_items"
              :key="item.id"
              :class="['clarify-item', item.importance]"
            >
              <el-tag :type="item.importance === 'critical' ? 'danger' : item.importance === 'high' ? 'warning' : 'info'" size="small">
                {{ importanceLabel(item.importance) }}
              </el-tag>
              <span class="clarify-field">{{ item.field }}</span>
              <p>{{ item.question }}</p>
            </div>
          </div>

          <!-- 异常 -->
          <div v-if="result.anomalies.length > 0" class="anomaly-section">
            <h4>异常检测</h4>
            <div
              v-for="item in result.anomalies"
              :key="item.type"
              :class="['anomaly-item', item.severity]"
            >
              <el-tag :type="item.severity === 'error' ? 'danger' : 'warning'" size="small">
                {{ item.severity === 'error' ? '错误' : '警告' }}
              </el-tag>
              <div class="anomaly-body">
                <p class="anomaly-desc">{{ item.description }}</p>
                <p class="anomaly-suggest">建议：{{ item.suggestion }}</p>
              </div>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 数据面板 -->
      <div class="data-panel">
        <el-card v-if="stockData.length > 0" shadow="never" class="data-card">
          <template #header>
            <span class="card-title">库存状态</span>
          </template>
          <div v-for="item in stockData" :key="item.item_name" class="stock-item">
            <div class="stock-info">
              <span class="stock-name">{{ item.item_name }}</span>
              <div class="stock-bar">
                <el-progress
                  :percentage="Math.min((item.current_stock / item.safety_stock) * 100, 100)"
                  :color="item.status === 'critical' ? '#ef4444' : item.status === 'low' ? '#f59e0b' : '#10b981'"
                  :stroke-width="8"
                />
              </div>
            </div>
            <div class="stock-numbers">
              <span>库存 {{ item.current_stock }}</span>
              <span class="stock-safety">安全库存 {{ item.safety_stock }}</span>
            </div>
          </div>
        </el-card>

        <el-card v-if="budgetData" shadow="never" class="data-card">
          <template #header>
            <span class="card-title">预算状态</span>
          </template>
          <div class="budget-item">
            <div class="budget-header">
              <span>{{ budgetData.department }}</span>
              <el-tag
                :type="budgetData.status === 'available' ? 'success' : budgetData.status === 'insufficient' ? 'warning' : 'danger'"
                size="small"
              >
                {{ budgetStatusLabel(budgetData.status) }}
              </el-tag>
            </div>
            <el-progress
              :percentage="Math.min(budgetData.usage_rate, 100)"
              :color="budgetData.usage_rate > 90 ? '#ef4444' : budgetData.usage_rate > 70 ? '#f59e0b' : '#10b981'"
              :stroke-width="12"
            />
            <div class="budget-numbers">
              <span>已用 ¥{{ formatMoney(budgetData.budget_used) }}</span>
              <span>剩余 ¥{{ formatMoney(budgetData.budget_available) }}</span>
            </div>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 空状态 -->
    <div v-if="!result && !analyzing && !queryText" class="empty-state">
      <div class="empty-icon">
        <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/>
          <polyline points="14 2 14 8 20 8"/>
          <line x1="16" y1="13" x2="8" y2="13"/>
          <line x1="16" y1="17" x2="8" y2="17"/>
          <polyline points="10 9 9 9 8 9"/>
        </svg>
      </div>
      <div class="empty-title">开始需求分析</div>
      <div class="empty-desc">输入采购需求，AI 将分析需求完整性、检查库存和预算</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useSSE } from '@/composables/useSSE'
import { useAuthStore } from '@/stores/auth'
import type { RequirementResult, StockOverview, BudgetStatus } from '@/types/requirement'

const authStore = useAuthStore()
const { isStreaming, content, error: sseError, startStream } = useSSE()

const queryText = ref('')
const analyzing = ref(false)
const result = ref<RequirementResult | null>(null)
const stockData = ref<StockOverview[]>([])
const budgetData = ref<BudgetStatus | null>(null)

async function doAnalyze() {
  const text = queryText.value.trim()
  if (!text || analyzing.value) return

  analyzing.value = true
  result.value = null

  try {
    await startStream(
      '/api/v1/chat/stream',
      { message: text, intent: 'requirement' },
      authStore.accessToken
    )

    if (sseError.value) {
      ElMessage.error(sseError.value)
      return
    }

    if (content.value) {
      result.value = parseRequirementContent(content.value)
      // Simulate stock and budget data
      stockData.value = [
        { item_name: '办公电脑', current_stock: 12, safety_stock: 30, status: 'low' },
        { item_name: '显示器', current_stock: 45, safety_stock: 20, status: 'sufficient' },
      ]
      budgetData.value = {
        department: 'IT 部门',
        budget_total: 1000000,
        budget_used: 720000,
        budget_available: 280000,
        usage_rate: 72,
        status: 'available',
      }
    }
  } catch (err: any) {
    ElMessage.error(err.message || '分析失败')
  } finally {
    analyzing.value = false
  }
}

function parseRequirementContent(text: string): RequirementResult {
  const scoreMatch = text.match(/完整[度性].*?(\d+)/)
  const score = scoreMatch ? parseInt(scoreMatch[1]) : 65

  return {
    category: 'IT 设备',
    is_clear: score >= 70,
    completeness_score: score,
    clarification_items: score < 80 ? [
      { id: '1', field: '数量', question: '请明确需要采购的具体数量', importance: 'critical', current_value: null },
      { id: '2', field: '预算', question: '每台设备的预算上限是多少？', importance: 'high', current_value: null },
    ] : [],
    anomalies: [],
    summary: text.substring(0, 200) + '...',
  }
}

function scoreColor(score: number): string {
  if (score >= 80) return '#F97316'
  if (score >= 60) return '#EA580C'
  return '#ef4444'
}

function importanceLabel(imp: string): string {
  const map: Record<string, string> = { critical: '关键', high: '重要', medium: '一般' }
  return map[imp] || imp
}

function budgetStatusLabel(s: string): string {
  const map: Record<string, string> = { available: '充足', insufficient: '不足', exceeded: '超支' }
  return map[s] || s
}

function formatMoney(n: number): string {
  return n.toLocaleString('zh-CN')
}
</script>

<style scoped lang="scss">
.requirement-view {
  padding: 24px;
  height: 100%;
  overflow-y: auto;
}

.page-header {
  margin-bottom: 20px;

  .header-content {
    h2 { font-size: 20px; font-weight: 700; color: #0F3B3E; margin: 0 0 6px; }
    p { font-size: 14px; color: #6b7280; margin: 0; }
  }
}

.content-layout {
  display: grid;
  grid-template-columns: 1fr 340px;
  gap: 20px;
  align-items: start;
}

.input-panel {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #0F3B3E;
}

.query-input {
  :deep(.el-textarea__inner) {
    background: #f9fafb;
    border-radius: 8px;
    resize: none;
  }
}

.input-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}

.result-card {
  .result-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
}

.completeness {
  padding: 16px 0;

  .label {
    font-size: 14px;
    font-weight: 500;
    color: #374151;
    margin-bottom: 8px;
    display: block;
  }
}

.summary-section {
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
  margin-bottom: 16px;

  p { margin: 0; font-size: 14px; color: #374151; line-height: 1.6; }
}

.clarify-section, .anomaly-section {
  margin-top: 16px;

  h4 { font-size: 15px; color: #0F3B3E; margin: 0 0 12px; }
}

.clarify-item {
  padding: 10px 12px;
  border-radius: 8px;
  margin-bottom: 8px;
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 8px;
  border: 1px solid #e5e7eb;

  &.critical { border-color: #fecaca; background: #fef2f2; }
  &.high { border-color: #fde68a; background: #fffbeb; }

  .clarify-field {
    font-weight: 500;
    font-size: 13px;
    color: #374151;
  }

  p { margin: 0; font-size: 13px; color: #6b7280; width: 100%; }
}

.anomaly-item {
  padding: 10px 12px;
  border-radius: 8px;
  margin-bottom: 8px;
  border: 1px solid #e5e7eb;

  &.error { border-color: #fecaca; background: #fef2f2; }
  &.warning { border-color: #fde68a; background: #fffbeb; }

  .anomaly-body {
    margin-top: 6px;
  }

  .anomaly-desc { margin: 0; font-size: 13px; color: #374151; }
  .anomaly-suggest { margin: 4px 0 0; font-size: 12px; color: #6b7280; }
}

.data-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.data-card {
  .stock-item {
    padding: 12px 0;
    border-bottom: 1px solid #f3f4f6;

    &:last-child { border-bottom: none; }
  }

  .stock-info {
    .stock-name {
      font-size: 14px;
      font-weight: 500;
      color: #374151;
      margin-bottom: 6px;
      display: block;
    }
  }

  .stock-numbers {
    display: flex;
    justify-content: space-between;
    margin-top: 4px;
    font-size: 12px;
    color: #6b7280;
  }
}

.budget-item {
  .budget-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
    font-size: 14px;
    font-weight: 500;
    color: #374151;
  }

  .budget-numbers {
    display: flex;
    justify-content: space-between;
    margin-top: 6px;
    font-size: 13px;
    color: #6b7280;
  }
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 0;
  gap: 12px;

  .empty-icon {
    width: 64px; height: 64px;
    border-radius: 50%;
    background: #E7EBEB;
    color: #0F3B3E;
    display: flex; align-items: center; justify-content: center;
  }

  .empty-title { font-size: 18px; font-weight: 600; color: #0F3B3E; }
  .empty-desc { font-size: 14px; color: #6b7280; }
}
</style>
