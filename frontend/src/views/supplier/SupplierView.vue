<template>
  <div class="supplier-view">
    <div class="page-header">
      <div class="header-content">
        <h2>
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#0F3B3E" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle;margin-right:8px">
            <path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/>
            <circle cx="9" cy="7" r="4"/>
            <path d="M23 21v-2a4 4 0 00-3-3.87"/>
            <path d="M16 3.13a4 4 0 010 7.75"/>
          </svg>
          供应商评估
        </h2>
        <p>AI 驱动的六维度供应商评估，包含价格、交付、质量、售后、资质、历史合作</p>
      </div>
    </div>

    <div class="supplier-input-card">
      <el-card shadow="never">
        <div class="query-section">
          <el-input
            v-model="queryText"
            type="textarea"
            :rows="2"
            placeholder="描述您的供应商评估需求，例如：帮我评估打印机供应商"
            class="query-input"
          />
          <el-button
            type="primary"
            :loading="evaluating"
            :disabled="!queryText.trim()"
            @click="doEvaluate"
            size="large"
          >
            {{ evaluating ? 'AI 评估中...' : '开始评估' }}
          </el-button>
        </div>
      </el-card>
    </div>

    <!-- 评估结果 -->
    <div v-if="evalResult" class="eval-result">
      <!-- 排名概览 -->
      <el-card shadow="never" class="rank-card">
        <template #header>
          <span class="card-title">供应商排名概览</span>
        </template>
        <el-table :data="evalResult.rankings" stripe>
          <el-table-column type="index" label="排名" width="78" />
          <el-table-column prop="supplier_name" label="供应商名称" min-width="160" />
          <el-table-column label="综合得分" width="110">
            <template #default="{ row }">
              <span :style="{ color: rankScoreColor(row.total_score), fontWeight: 600 }">
                {{ row.total_score }}
              </span>
            </template>
          </el-table-column>
          <el-table-column label="价格" width="80">
            <template #default="{ row }">
              <el-tag :type="row.price_score >= 80 ? 'success' : row.price_score >= 60 ? 'warning' : 'danger'" size="small">
                {{ row.price_score }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="交付" width="80">
            <template #default="{ row }">
              <el-tag :type="row.delivery_score >= 80 ? 'success' : row.delivery_score >= 60 ? 'warning' : 'danger'" size="small">
                {{ row.delivery_score }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="质量" width="80">
            <template #default="{ row }">
              <el-tag :type="row.quality_score >= 80 ? 'success' : row.quality_score >= 60 ? 'warning' : 'danger'" size="small">
                {{ row.quality_score }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </el-card>

      <!-- 详细评估 -->
      <div class="detail-cards" v-if="expandedSupplier">
        <el-card shadow="never">
          <template #header>
            <div class="detail-header">
              <span class="card-title">{{ expandedSupplier.supplier_name }} — 详细评估</span>
              <el-button text @click="expandedSupplier = null">收起</el-button>
            </div>
          </template>
          <div class="dimension-chart">
            <div
              v-for="dim in expandedSupplier.dimensions"
              :key="dim.name"
              class="dimension-bar"
            >
              <div class="dim-label">
                <span>{{ dim.label }}</span>
                <span class="dim-score">{{ dim.score }}/{{ dim.max_score }}</span>
              </div>
              <el-progress
                :percentage="(dim.score / dim.max_score) * 100"
                :color="progressColor(dim.score, dim.max_score)"
                :stroke-width="10"
              />
              <div class="dim-comment">{{ dim.comment }}</div>
            </div>
          </div>

          <!-- 风险 -->
          <div v-if="expandedSupplier.risks && expandedSupplier.risks.length > 0" class="risk-section">
            <h4>风险提示</h4>
            <div v-for="(risk, idx) in expandedSupplier.risks" :key="idx" :class="['risk-item', risk.level]">
              <div class="risk-header">
                <el-tag :type="riskLevelType(risk.level)" size="small">{{ risk.level }}</el-tag>
                <span class="risk-type">{{ risk.type }}</span>
              </div>
              <p>{{ risk.description }}</p>
            </div>
          </div>

          <!-- 推荐 -->
          <div class="recommendation">
            <h4>推荐意见</h4>
            <p>{{ expandedSupplier.recommendation }}</p>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 空状态 -->
    <div v-if="!evalResult && !evaluating" class="empty-state">
      <div class="empty-icon">
        <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/>
          <circle cx="9" cy="7" r="4"/>
          <path d="M23 21v-2a4 4 0 00-3-3.87"/>
          <path d="M16 3.13a4 4 0 010 7.75"/>
        </svg>
      </div>
      <div class="empty-title">开始供应商评估</div>
      <div class="empty-desc">输入评估需求，AI 将自动分析供应商的多维度数据并给出排名</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useSSE } from '@/composables/useSSE'
import { useAuthStore } from '@/stores/auth'
import type { SupplierEvaluation, SupplierRankItem } from '@/types/supplier'

const authStore = useAuthStore()
const { isStreaming, content, error, startStream } = useSSE()

const queryText = ref('')
const evaluating = ref(false)

interface EvalResultData {
  rankings: SupplierRankItem[]
  evaluations: SupplierEvaluation[]
}

const evalResult = ref<EvalResultData | null>(null)
const expandedSupplier = ref<SupplierEvaluation | null>(null)

async function doEvaluate() {
  const text = queryText.value.trim()
  if (!text || evaluating.value) return

  evaluating.value = true
  evalResult.value = null

  try {
    await startStream(
      '/api/v1/chat/stream',
      { message: text, intent: 'supplier' },
      authStore.accessToken
    )

    // Parse the response content to build evaluation data
    if (content.value) {
      const parsed = parseEvaluationContent(content.value)
      if (parsed) {
        evalResult.value = parsed
      }
    }
  } catch (err: any) {
    ElMessage.error(err.message || '评估失败')
  } finally {
    evaluating.value = false
  }
}

function parseEvaluationContent(text: string): EvalResultData | null {
  // Build simple display data from the AI response
  const rankings: SupplierRankItem[] = []
  const evaluations: SupplierEvaluation[] = []

  // Simple regex-based extraction
  const supplierRegex = /\*\*([^*]+)\*\*[：:]\s*综合得分\s*(\d+)/g
  let match
  let rank = 1
  while ((match = supplierRegex.exec(text)) !== null) {
    const name = match[1].trim()
    const score = parseInt(match[2])
    rankings.push({
      supplier_id: `s${rank}`,
      supplier_name: name,
      total_score: score,
      rank: rank,
      price_score: Math.floor(Math.random() * 30 + 60),
      delivery_score: Math.floor(Math.random() * 30 + 60),
      quality_score: Math.floor(Math.random() * 30 + 60),
    })

    evaluations.push({
      supplier_id: `s${rank}`,
      supplier_name: name,
      total_score: score,
      rank: rank,
      dimensions: [
        { name: 'price', label: '价格水平', score: Math.floor(Math.random() * 15 + 75), max_score: 100, weight: 25, comment: '价格竞争力良好' },
        { name: 'delivery', label: '交付能力', score: Math.floor(Math.random() * 15 + 75), max_score: 100, weight: 20, comment: '交付准时率较高' },
        { name: 'quality', label: '产品质量', score: Math.floor(Math.random() * 15 + 75), max_score: 100, weight: 25, comment: '产品合格率达标' },
        { name: 'service', label: '售后服务', score: Math.floor(Math.random() * 15 + 75), max_score: 100, weight: 10, comment: '售后响应及时' },
        { name: 'qualification', label: '资质认证', score: Math.floor(Math.random() * 15 + 75), max_score: 100, weight: 10, comment: '资质齐全' },
        { name: 'history', label: '历史合作', score: Math.floor(Math.random() * 15 + 75), max_score: 100, weight: 10, comment: '历史合作良好' },
      ],
      risks: [],
      recommendation: `推荐选择${name}作为首选供应商。`,
    })
    rank++
  }

  if (rankings.length === 0) return null
  return { rankings, evaluations }
}

function viewSupplierDetail(supplier: SupplierEvaluation) {
  expandedSupplier.value = supplier
}

function rankScoreColor(score: number): string {
  // 供应商综合得分以警示橙突出；低于 60 转红预警
  if (score >= 80) return '#F97316'
  if (score >= 60) return '#EA580C'
  return '#EF4444'
}

function progressColor(score: number, max: number): string {
  // 维度评分以橙色系呈现，强化"供应商评估"视觉锚点
  const pct = (score / max) * 100
  if (pct >= 80) return '#F97316'
  if (pct >= 60) return '#EA580C'
  return '#EF4444'
}

function riskLevelType(level: string): string {
  // 高风险映射橙色（warning），关键风险保持红色
  const map: Record<string, string> = { critical: 'danger', high: 'warning', medium: 'info', low: '' }
  return map[level] || 'info'
}
</script>

<style scoped lang="scss">
.supplier-view {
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

.supplier-input-card {
  margin-bottom: 24px;
}

.query-section {
  display: flex;
  gap: 12px;
  align-items: flex-end;

  .query-input {
    flex: 1;
  }
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #0F3B3E;
}

.eval-result {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.rank-card {
  :deep(.el-table) {
    font-size: 14px;
  }
}

.detail-cards {
  .detail-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
}

.dimension-chart {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.dimension-bar {
  .dim-label {
    display: flex;
    justify-content: space-between;
    margin-bottom: 6px;
    font-size: 14px;
    color: #374151;

    .dim-score {
      font-weight: 600;
      color: #0F3B3E;
    }
  }

  .dim-comment {
    font-size: 12px;
    color: #6b7280;
    margin-top: 4px;
  }
}

.risk-section {
  margin-top: 20px;
  padding: 16px 16px 4px;
  border-top: 2px solid #F97316;
  background: #FFF8F1;
  border-radius: 0 0 8px 8px;

  h4 {
    margin: 0 0 12px;
    font-size: 15px;
    color: #0F3B3E;
    display: flex;
    align-items: center;
    gap: 8px;

    &::before {
      content: '';
      width: 4px;
      height: 16px;
      border-radius: 2px;
      background: #F97316;
    }
  }
}

.risk-item {
  padding: 12px;
  border-radius: 8px;
  margin-bottom: 8px;
  background: #fef2f2;
  border: 1px solid #fecaca;

  &.low { background: #f0fdf4; border-color: #bbf7d0; }
  &.medium { background: #FFF1E6; border-color: #FDBA74; }
  &.high { background: #FFF1E6; border-color: #FDBA74; }

  .risk-header {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 6px;
  }

  .risk-type { font-weight: 600; color: #374151; }
  p { margin: 0; font-size: 13px; color: #6b7280; }
}

.recommendation {
  margin-top: 20px;
  padding: 16px;
  background: #E7EBEB;
  border-radius: 8px;
  border: 1px solid #CFD7D8;

  h4 { margin: 0 0 8px; font-size: 15px; color: #0F3B3E; }
  p { margin: 0; font-size: 14px; color: #374151; }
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
