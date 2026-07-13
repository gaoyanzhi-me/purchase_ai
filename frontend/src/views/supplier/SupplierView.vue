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

    <!-- 输入区 -->
    <el-card shadow="never" class="input-card">
      <div class="query-section">
        <el-input
          v-model="queryText"
          type="textarea"
          :rows="2"
          placeholder="描述您的供应商评估需求，例如：帮我评估打印机供应商"
          class="query-input"
          :disabled="stage === 'streaming'"
        />
        <el-button
          type="primary"
          :loading="stage === 'streaming'"
          :disabled="!queryText.trim() || stage === 'streaming'"
          @click="doEvaluate"
          size="large"
        >
          {{ stage === 'streaming' ? 'AI 评估中...' : '开始评估' }}
        </el-button>
      </div>
    </el-card>

    <!-- Deep Thinking 过程面板 -->
    <transition name="thinking-panel">
      <div
        v-if="stage === 'streaming' && thinkingSteps.length > 0"
        class="thinking-panel"
      >
        <div class="thinking-header" @click="thinkingCollapsed = !thinkingCollapsed">
          <div class="thinking-header-left">
            <span class="thinking-icon">
              <span class="thinking-pulse"></span>
            </span>
            <span class="thinking-title">AI 思考过程</span>
          </div>
          <el-icon class="thinking-collapse-arrow" :class="{ collapsed: thinkingCollapsed }">
            <ArrowDown />
          </el-icon>
        </div>
        <transition name="thinking-body">
          <div v-show="!thinkingCollapsed" class="thinking-body">
            <div
              v-for="(step, idx) in thinkingSteps"
              :key="step.node"
              :class="['thinking-step', step.status]"
            >
              <div class="step-indicator">
                <span v-if="step.status === 'running'" class="step-spinner">
                  <span class="dot-pulse"></span>
                </span>
                <span v-else class="step-check">&#10003;</span>
              </div>
              <div class="step-content">
                <span class="step-label">{{ step.label }}</span>
                <span v-if="step.status === 'running'" class="step-running-dots">
                  <span class="dot"></span><span class="dot"></span><span class="dot"></span>
                </span>
              </div>
            </div>
          </div>
        </transition>
      </div>
    </transition>

    <!-- 流式 Markdown 展示 -->
    <el-card v-if="markdownContent && (stage === 'streaming' || (stage === 'done' && !evalResult))" shadow="never" class="markdown-card">
      <template #header>
        <span class="card-title">AI 分析报告</span>
      </template>
      <div class="markdown-body" v-html="renderedMarkdown"></div>
    </el-card>

    <!-- 评估结果 -->
    <div v-if="evalResult" class="eval-result">
      <!-- 排名概览 -->
      <el-card shadow="never" class="rank-card">
        <template #header>
          <div class="rank-header">
            <span class="card-title">供应商排名概览</span>
            <span class="rank-summary" v-if="evalResult.summary">{{ evalResult.summary }}</span>
          </div>
        </template>
        <el-table :data="evalResult.rankings" stripe @row-click="viewSupplierDetail">
          <el-table-column type="index" label="排名" width="70" />
          <el-table-column prop="supplier_name" label="供应商名称" min-width="140" />
          <el-table-column label="综合评级" width="180">
            <template #default="{ row }">
              <div class="star-cell">
                <span class="stars" v-html="renderStars(row.total_star || 0)"></span>
                <span class="score-text">{{ row.total_score }}分</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="价格" width="130">
            <template #default="{ row }">
              <span class="mini-stars" v-html="renderStars(row.price_star || 0)"></span>
            </template>
          </el-table-column>
          <el-table-column label="交付" width="130">
            <template #default="{ row }">
              <span class="mini-stars" v-html="renderStars(row.delivery_star || 0)"></span>
            </template>
          </el-table-column>
          <el-table-column label="质量" width="130">
            <template #default="{ row }">
              <span class="mini-stars" v-html="renderStars(row.quality_star || 0)"></span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button text type="primary" size="small" @click.stop="viewSupplierDetail(row)">
                查看详情
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>

      <!-- 详细评估 -->
      <div class="detail-cards" v-if="expandedSupplier">
        <el-card shadow="never">
          <template #header>
            <div class="detail-header">
              <div class="detail-title-group">
                <span class="card-title">{{ expandedSupplier.supplier_name }}</span>
                <span class="detail-overall">
                  <span class="stars large" v-html="renderStars(expandedSupplier.total_star || 0)"></span>
                  <span class="overall-score">{{ expandedSupplier.total_score }}分</span>
                </span>
              </div>
              <el-button text @click="expandedSupplier = null">收起</el-button>
            </div>
          </template>

          <!-- 六维度星星评级 -->
          <div class="dimension-stars">
            <div
              v-for="dim in expandedSupplier.dimensions"
              :key="dim.name"
              class="dim-row"
            >
              <div class="dim-info">
                <span class="dim-name">{{ dim.label }}</span>
                <span class="dim-weight">权重 {{ (dim.weight * 100).toFixed(0) }}%</span>
              </div>
              <div class="dim-rating">
                <span class="stars" v-html="renderStars(dim.star_rating || 0)"></span>
                <span class="dim-score">{{ dim.score }}分</span>
              </div>
              <div v-if="dim.comment" class="dim-comment">{{ dim.comment }}</div>
            </div>
          </div>

          <!-- 风险 -->
          <div v-if="expandedSupplier.risks && expandedSupplier.risks.length > 0" class="risk-section">
            <h4>风险提示</h4>
            <div v-for="(risk, idx) in expandedSupplier.risks" :key="idx" :class="['risk-item', risk.level]">
              <div class="risk-header">
                <el-tag :type="riskLevelType(risk.level)" size="small">{{ riskLevelLabel(risk.level) }}</el-tag>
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
    <div v-if="!evalResult && stage === 'idle'" class="empty-state">
      <div class="empty-icon">
        <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/>
          <circle cx="9" cy="7" r="4"/>
          <path d="M23 21v-2a4 4 0 00-3-3.87"/>
          <path d="M16 3.13a4 4 0 010 7.75"/>
        </svg>
      </div>
      <div class="empty-title">开始供应商评估</div>
      <div class="empty-desc">输入评估需求，AI 将自动分析供应商的多维度数据并给出星级排名</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'
import { useSSE } from '@/composables/useSSE'
import { useAuthStore } from '@/stores/auth'
import { useSupplierStore } from '@/stores/supplier'
import { createSessionApi } from '@/api/session'
import { saveMessageApi, getMessagesApi } from '@/api/message'
import type { SupplierEvaluation, SupplierRankItem } from '@/types/supplier'

const route = useRoute()
const router = useRouter()

interface EvalResultData {
  rankings: SupplierRankItem[]
  evaluations: SupplierEvaluation[]
  summary?: string
}

const authStore = useAuthStore()
const supplierStore = useSupplierStore()
const { content, error: sseError, startStream, on: onSSE, abort } = useSSE()

const queryText = ref('')
const stage = ref<'idle' | 'streaming' | 'done'>('idle')
const evalResult = ref<EvalResultData | null>(null)
const expandedSupplier = ref<SupplierEvaluation | null>(null)
const markdownContent = ref('')
const sessionId = ref('')
const assistantMessageId = ref<string | null>(null)

// === Deep Thinking 面板状态 ===
interface ThinkingStep {
  node: string
  label: string
  status: 'running' | 'done'
}

const thinkingSteps = ref<ThinkingStep[]>([])
const thinkingCollapsed = ref(false)

const nodeLabelMap: Record<string, string> = {
  context_prepare: '正在查询供应商数据（报价、交付、质量、资质）',
  reasoning: 'AI 正在进行六维度加权评分',
  result_format: '正在生成评估报告',
}

// ===== 星星渲染 =====
// 使用 SVG 星星，支持半星
function renderStars(rating: number): string {
  // 限制在 0-5 范围
  rating = Math.max(0, Math.min(5, rating))
  // rating: 0-5，半星步进
  const fullStars = Math.floor(rating)
  const hasHalf = (rating % 1) >= 0.25 && (rating % 1) < 0.75
  const roundUp = (rating % 1) >= 0.75
  const totalFull = Math.min(5, roundUp ? fullStars + 1 : fullStars)
  const emptyStars = Math.max(0, 5 - totalFull - (hasHalf ? 1 : 0))

  let html = ''
  // 满星
  for (let i = 0; i < totalFull; i++) {
    html += '<svg class="star-icon full" viewBox="0 0 24 24" width="18" height="18"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" fill="#F97316" stroke="#F97316" stroke-width="1"/></svg>'
  }
  // 半星
  if (hasHalf) {
    html += '<svg class="star-icon half" viewBox="0 0 24 24" width="18" height="18"><defs><linearGradient id="halfGrad"><stop offset="50%" stop-color="#F97316"/><stop offset="50%" stop-color="#E5E7EB"/></linearGradient></defs><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" fill="url(#halfGrad)" stroke="#F97316" stroke-width="1"/></svg>'
  }
  // 空星
  for (let i = 0; i < emptyStars; i++) {
    html += '<svg class="star-icon empty" viewBox="0 0 24 24" width="18" height="18"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" fill="#E5E7EB" stroke="#D1D5DB" stroke-width="1"/></svg>'
  }
  return html
}

// 生成 session ID（UUID v4 格式，与后端保持一致）
function generateSessionId(): string {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return crypto.randomUUID()
  }
  // Fallback: 手动生成 UUID v4
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0
    const v = c === 'x' ? r : (r & 0x3) | 0x8
    return v.toString(16)
  })
}

// 注册 structured_data 事件处理
onSSE('structured_data', (raw: Record<string, unknown>) => {
  const data = (raw.data || raw) as Record<string, unknown>
  if (data.rankings && data.evaluations) {
    evalResult.value = {
      rankings: data.rankings as SupplierRankItem[],
      evaluations: data.evaluations as SupplierEvaluation[],
      summary: data.summary as string | undefined,
    }
    stage.value = 'done'

    // 自动展开第一个供应商详情
    if (evalResult.value.evaluations.length > 0) {
      expandedSupplier.value = evalResult.value.evaluations[0]
    }

    // 评估结果到达后，延迟折叠思考面板
    setTimeout(() => {
      thinkingCollapsed.value = true
    }, 800)
  }
})

// 注册 node_start 事件处理（Deep Thinking 进度）
onSSE('node_start', (raw: Record<string, unknown>) => {
  const nodeName = raw.node as string
  if (!nodeLabelMap[nodeName]) return

  const existing = thinkingSteps.value.find(s => s.node === nodeName)
  if (existing) {
    existing.status = 'running'
    return
  }

  // 将上一个运行中的步骤标记为完成
  for (const step of thinkingSteps.value) {
    if (step.status === 'running') step.status = 'done'
  }

  thinkingSteps.value.push({ node: nodeName, label: nodeLabelMap[nodeName], status: 'running' })
  thinkingCollapsed.value = false
})

// 注册 node_end 事件处理
onSSE('node_end', (raw: Record<string, unknown>) => {
  const nodeName = raw.node as string
  if (!nodeLabelMap[nodeName]) return

  const step = thinkingSteps.value.find(s => s.node === nodeName)
  if (step) {
    step.status = 'done'
  }
})

onUnmounted(() => {
  abort()
})

// 监听 store 中 currentSessionId 变化（从历史面板选择）
watch(() => supplierStore.currentSessionId, async (newId) => {
  if (newId && newId !== sessionId.value) {
    await loadState(newId)
  } else if (!newId) {
    newEvaluation()
  }
})

// ===== 状态持久化 =====

async function loadState(sid: string) {
  try {
    const res = await getMessagesApi(sid, 1, 200)
    if (!res || !res.items || res.items.length === 0) {
      sessionId.value = sid
      stage.value = 'idle'
      return
    }

    sessionId.value = sid

    // 找用户消息作为评估描述
    const userMsg = res.items.find(m => m.role === 'user')
    if (userMsg) {
      queryText.value = userMsg.content
    }

    // 找 AI 回复中的结构化结果
    const assistantMsgs = res.items.filter(m => m.role === 'assistant')
    for (const msg of assistantMsgs) {
      if (msg.result_data) {
        const rd = msg.result_data as Record<string, unknown>
        if (rd.rankings && rd.evaluations) {
          assistantMessageId.value = msg.id
          evalResult.value = {
            rankings: rd.rankings as SupplierRankItem[],
            evaluations: rd.evaluations as SupplierEvaluation[],
            summary: rd.summary as string | undefined,
          }
          stage.value = 'done'
          markdownContent.value = ''
          // 自动展开第一个
          if (evalResult.value.evaluations.length > 0) {
            expandedSupplier.value = evalResult.value.evaluations[0]
          }
          return
        }
      }
    }

    // 没有结构化数据，只恢复 markdown 内容
    if (assistantMsgs.length > 0) {
      markdownContent.value = assistantMsgs[assistantMsgs.length - 1].content || ''
      stage.value = 'idle'
    }
  } catch (e) {
    console.error('加载供应商评估状态失败:', e)
    sessionId.value = sid
    stage.value = 'idle'
  }
}

function newEvaluation() {
  sessionId.value = ''  // 清空 session_id，在 doEvaluate 中会调用 createSessionApi 创建新会话
  stage.value = 'idle'
  evalResult.value = null
  expandedSupplier.value = null
  markdownContent.value = ''
  queryText.value = ''
  assistantMessageId.value = null
  thinkingSteps.value = []
  thinkingCollapsed.value = false
  supplierStore.setCurrentSessionId('')
  localStorage.removeItem('supplier_session_id')
}

onMounted(async () => {
  // 从 AI 对话跳转过来，携带输入内容和会话 ID
  const queryInput = route.query.input as string
  const querySessionId = route.query.session_id as string
  const skipSaveUserMsg = route.query.skip_save_user_msg === 'true'
  if (queryInput) {
    queryText.value = queryInput
    // 使用传入的会话 ID（继承对话）
    if (querySessionId) {
      sessionId.value = querySessionId
      localStorage.setItem('supplier_session_id', querySessionId)
      supplierStore.setCurrentSessionId(querySessionId)
    }
    // 清除 query 参数避免刷新重复执行
    router.replace({ path: '/supplier' })
    // 延迟执行，确保页面渲染完成
    setTimeout(() => doEvaluate(skipSaveUserMsg), 100)
    return
  }

  // 从 localStorage 恢复 session
  const savedSid = localStorage.getItem('supplier_session_id')
  if (savedSid) {
    await loadState(savedSid)
    supplierStore.setCurrentSessionId(savedSid)
  }
  // 注意：不在这里生成 session_id，而是在 doEvaluate 中调用 createSessionApi 创建
})

// ===== 计算属性 =====

const renderedMarkdown = computed(() => {
  let text = markdownContent.value
  text = text.replace(/^### (.+)$/gm, '<h4>$1</h4>')
  text = text.replace(/^## (.+)$/gm, '<h3>$1</h3>')
  text = text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  text = text.replace(/^- (.+)$/gm, '<li>$1</li>')
  text = text.replace(/^(\d+)\. (.+)$/gm, '<li>$2</li>')
  text = text.replace(/\|(.+)\|/g, (match) => {
    if (match.includes('---')) return ''
    const cells = match.split('|').filter(Boolean).map(c => `<td>${c.trim()}</td>`).join('')
    return `<tr>${cells}</tr>`
  })
  text = text.replace(/\n/g, '<br/>')
  return text
})

// ===== 方法 =====

async function doEvaluate(skipSaveUserMsg = false) {
  const text = queryText.value.trim()
  if (!text || stage.value === 'streaming') return

  stage.value = 'streaming'
  evalResult.value = null
  expandedSupplier.value = null
  markdownContent.value = ''
  thinkingSteps.value = []
  thinkingCollapsed.value = false

  // 如果没有会话 ID（非跳转场景），创建新会话
  if (!sessionId.value) {
    try {
      const sessionRes = await createSessionApi({
        title: text.substring(0, 50),
        category: 'supplier',
      })
      sessionId.value = sessionRes.session_id
      // 保存 session ID 到 localStorage（仅在创建成功后）
      localStorage.setItem('supplier_session_id', sessionId.value)
      supplierStore.setCurrentSessionId(sessionId.value)
    } catch (e) {
      console.error('创建会话失败:', e)
      ElMessage.error('创建会话失败')
      stage.value = 'idle'
      return
    }
  }

  // 保存用户消息（仅在非跳转场景，避免重复保存）
  if (!skipSaveUserMsg) {
    try {
      await saveMessageApi({
        session_id: sessionId.value,
        role: 'user',
        content: text,
      })
    } catch (e) {
      console.error('保存用户消息失败:', e)
    }
  }

  try {
    await startStream(
      '/api/v1/chat/stream',
      { message: text, session_id: sessionId.value, intent: 'supplier' },
      authStore.accessToken
    )

    if (sseError.value) {
      ElMessage.error(sseError.value)
      stage.value = 'idle'
      return
    }

    // 流式内容作为 markdown 备份
    markdownContent.value = content.value

    if (!evalResult.value) {
      // structured_data 未到达
      ElMessage.warning('未获取到结构化评估数据，请查看下方报告')
      stage.value = 'done'
    } else {
      // 等待至少1秒，确保用户消息先保存完成（按时间顺序）
      await new Promise(resolve => setTimeout(resolve, 1000))

      // 评估完成，保存 AI 回复
      try {
        const savedMsg = await saveMessageApi({
          session_id: sessionId.value,
          role: 'assistant',
          content: content.value,
          result_data: evalResult.value as unknown as Record<string, unknown>,
        })
        assistantMessageId.value = savedMsg?.id || null
      } catch (e) {
        console.error('保存AI消息失败:', e)
      }
      // 刷新历史列表
      await supplierStore.loadHistory()
    }
  } catch (err: any) {
    ElMessage.error(err.message || '评估失败')
    stage.value = 'idle'
  }
}

function viewSupplierDetail(row: SupplierRankItem | SupplierEvaluation) {
  if (!evalResult.value) return
  // 从 evaluations 中找到对应的供应商
  const evalItem = evalResult.value.evaluations.find(
    e => e.supplier_id === row.supplier_id || e.supplier_name === (row as any).supplier_name
  )
  if (evalItem) {
    expandedSupplier.value = evalItem
  }
}

function riskLevelType(level: string): string {
  const map: Record<string, string> = {
    critical: 'danger', '严重风险': 'danger',
    high: 'warning', '高风险': 'warning',
    medium: 'info', '中风险': 'info',
    low: '', '低风险': '',
    '优质': 'success',
  }
  return map[level] || 'info'
}

function riskLevelLabel(level: string): string {
  const map: Record<string, string> = {
    critical: '严重风险', high: '高风险', medium: '中风险', low: '低风险',
    '严重风险': '严重风险', '高风险': '高风险', '中风险': '中风险', '低风险': '低风险',
    '优质': '优质',
  }
  return map[level] || level
}
</script>

<style scoped lang="scss">
.supplier-view {
  padding: 24px;
  height: 100%;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.page-header {
  flex-shrink: 0;

  .header-content {
    h2 { font-size: 20px; font-weight: 700; color: #0F3B3E; margin: 0 0 6px; }
    p { font-size: 14px; color: #6b7280; margin: 0; }
  }
}

.input-card {
  flex-shrink: 0;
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

// ===== 星星样式 =====
.stars {
  display: inline-flex;
  align-items: center;
  gap: 2px;

  &.large {
    gap: 4px;

    :deep(.star-icon) {
      width: 24px;
      height: 24px;
    }
  }
}

.mini-stars {
  display: inline-flex;
  align-items: center;
  gap: 1px;

  :deep(.star-icon) {
    width: 14px;
    height: 14px;
  }
}

.star-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.score-text {
  font-size: 13px;
  color: #6b7280;
  font-weight: 500;
}

// ===== Deep Thinking 面板 =====
.thinking-panel {
  background: #0f172a;
  border-radius: 12px;
  overflow: hidden;
  flex-shrink: 0;
}

.thinking-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 20px;
  cursor: pointer;
  user-select: none;
  transition: background 0.15s;

  &:hover {
    background: rgba(255, 255, 255, 0.05);
  }
}

.thinking-header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.thinking-icon {
  position: relative;
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.thinking-pulse {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #60a5fa;
  animation: pulse-glow 1.5s ease-in-out infinite;
}

@keyframes pulse-glow {
  0%, 100% { box-shadow: 0 0 0 0 rgba(96, 165, 250, 0.4); }
  50% { box-shadow: 0 0 0 8px rgba(96, 165, 250, 0); }
}

.thinking-title {
  font-size: 14px;
  font-weight: 600;
  color: #e2e8f0;
}

.thinking-collapse-arrow {
  font-size: 14px;
  color: #64748b;
  transition: transform 0.25s;

  &.collapsed {
    transform: rotate(-90deg);
  }
}

.thinking-body {
  padding: 0 20px 16px;
}

.thinking-step {
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 8px 0;
  padding-left: 4px;

  &:not(:last-child)::before {
    content: '';
    position: absolute;
    left: 13px;
    top: 30px;
    bottom: -8px;
    width: 2px;
    background: #1e293b;
  }

  &.done:not(:last-child)::before {
    background: #334155;
  }
}

.step-indicator {
  width: 24px;
  height: 24px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: #1e293b;
}

.thinking-step.done .step-indicator {
  background: #166534;
}

.step-spinner {
  display: flex;
  align-items: center;
  justify-content: center;
}

.dot-pulse {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #60a5fa;
  animation: dot-blink 1s ease-in-out infinite;
}

@keyframes dot-blink {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.4; transform: scale(0.7); }
}

.step-check {
  font-size: 12px;
  color: #4ade80;
  font-weight: 700;
}

.step-content {
  display: flex;
  align-items: center;
  gap: 4px;
  padding-top: 2px;
  min-height: 24px;
}

.step-label {
  font-size: 13px;
  color: #cbd5e1;
  line-height: 1.4;
}

.thinking-step.done .step-label {
  color: #94a3b8;
}

.step-running-dots {
  display: inline-flex;
  gap: 3px;
  margin-left: 4px;

  .dot {
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: #60a5fa;
    animation: typing-dot 1.4s ease-in-out infinite;

    &:nth-child(2) { animation-delay: 0.2s; }
    &:nth-child(3) { animation-delay: 0.4s; }
  }
}

@keyframes typing-dot {
  0%, 60%, 100% { opacity: 0.2; transform: translateY(0); }
  30% { opacity: 1; transform: translateY(-3px); }
}

// ===== Thinking Panel 过渡动画 =====
.thinking-panel-enter-active {
  animation: panel-slide-in 0.35s ease-out;
}

.thinking-panel-leave-active {
  animation: panel-slide-out 0.25s ease-in;
}

@keyframes panel-slide-in {
  from { opacity: 0; transform: translateY(-10px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes panel-slide-out {
  from { opacity: 1; transform: translateY(0); }
  to { opacity: 0; transform: translateY(-10px); }
}

.thinking-body-enter-active {
  transition: all 0.3s ease-out;
}

.thinking-body-leave-active {
  transition: all 0.2s ease-in;
}

.thinking-body-enter-from,
.thinking-body-leave-to {
  opacity: 0;
  max-height: 0;
  padding-top: 0;
  padding-bottom: 0;
}

// ===== 流式 Markdown =====
.markdown-card {
  flex-shrink: 0;
}

.markdown-body {
  font-size: 14px;
  line-height: 1.8;
  color: #374151;

  :deep(h3) { font-size: 16px; color: #0F3B3E; margin: 16px 0 8px; }
  :deep(h4) { font-size: 14px; color: #0F3B3E; margin: 12px 0 6px; }
  :deep(strong) { color: #111827; }
  :deep(li) { margin: 4px 0; padding-left: 16px; }
  :deep(td) { padding: 4px 8px; border-bottom: 1px solid #f3f4f6; }
}

// ===== 评估结果 =====
.eval-result {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.rank-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;

  .rank-summary {
    font-size: 13px;
    color: #6b7280;
    font-weight: 400;
  }
}

.rank-card {
  :deep(.el-table) {
    font-size: 14px;
    cursor: pointer;
  }
}

.detail-cards {
  .detail-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  .detail-title-group {
    display: flex;
    align-items: center;
    gap: 16px;
  }

  .detail-overall {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .overall-score {
    font-size: 18px;
    font-weight: 700;
    color: #F97316;
  }
}

// ===== 六维度星星评级 =====
.dimension-stars {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.dim-row {
  padding: 12px 16px;
  background: #f9fafb;
  border-radius: 8px;
  border: 1px solid #f3f4f6;

  .dim-info {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 8px;

    .dim-name {
      font-size: 15px;
      font-weight: 600;
      color: #0F3B3E;
    }

    .dim-weight {
      font-size: 12px;
      color: #9ca3af;
    }
  }

  .dim-rating {
    display: flex;
    align-items: center;
    gap: 12px;

    .dim-score {
      font-size: 14px;
      font-weight: 600;
      color: #F97316;
    }
  }

  .dim-comment {
    font-size: 13px;
    color: #6b7280;
    margin-top: 8px;
    padding-top: 8px;
    border-top: 1px solid #f3f4f6;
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

  &.low, &.低风险 { background: #f0fdf4; border-color: #bbf7d0; }
  &.medium, &.中风险 { background: #FFF1E6; border-color: #FDBA74; }
  &.high, &.高风险 { background: #fef2f2; border-color: #fecaca; }
  &.critical, &.严重风险 { background: #fef2f2; border-color: #fecaca; }
  &.优质 { background: #ecfdf5; border-color: #6ee7b7; }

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

// ===== 空状态 =====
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
