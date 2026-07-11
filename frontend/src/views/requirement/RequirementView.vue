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
      <!-- 左侧主区域 -->
      <div class="main-panel">
        <!-- 输入区 -->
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
            :disabled="stage === 'streaming'"
          />
          <div class="input-actions">
            <el-button
              type="primary"
              :loading="stage === 'streaming'"
              :disabled="!queryText.trim() || stage !== 'idle'"
              @click="doAnalyze"
              size="large"
            >
              {{ stage === 'streaming' ? 'AI 分析中...' : '分析需求' }}
            </el-button>
          </div>
        </el-card>

        <!-- 流式 Markdown 展示（分析完成后折叠） -->
        <el-card v-if="markdownContent" shadow="never" class="stream-card">
          <template #header>
            <div class="stream-header">
              <span class="card-title">AI 分析报告</span>
              <el-button
                v-if="stage === 'analyzed' || stage === 'submitted'"
                text
                size="small"
                @click="showMarkdown = !showMarkdown"
              >
                {{ showMarkdown ? '收起' : '展开' }}
              </el-button>
            </div>
          </template>
          <div v-show="showMarkdown" class="markdown-body" v-html="renderedMarkdown"></div>
        </el-card>

        <!-- 结构化分析卡片 -->
        <el-card v-if="analysis" shadow="never" class="analysis-card">
          <template #header>
            <div class="analysis-header">
              <span class="card-title">需求分析结果</span>
              <el-tag :type="analysis.is_clear ? 'success' : 'warning'" size="large">
                {{ analysis.is_clear ? '需求清晰' : '需要补充' }}
              </el-tag>
            </div>
          </template>

          <!-- 完整度 -->
          <div class="completeness">
            <div class="completeness-header">
              <span class="label">需求完整度</span>
              <span class="score">{{ analysis.completeness_score }}%</span>
            </div>
            <el-progress
              :percentage="analysis.completeness_score"
              :color="scoreColor(analysis.completeness_score)"
              :stroke-width="12"
            />
          </div>

          <!-- 摘要 -->
          <div class="summary-section">
            <p>{{ analysis.summary }}</p>
          </div>

          <!-- 已识别信息 -->
          <div v-if="analysis.identified_fields.length > 0" class="identified-section">
            <h4>✅ 已识别的信息</h4>
            <div class="field-tags">
              <el-tag v-for="f in analysis.identified_fields" :key="f" type="success" effect="plain">
                {{ f }}
              </el-tag>
            </div>
          </div>

          <!-- 待补充信息 -->
          <div v-if="stage === 'analyzed'" class="missing-section">
            <h4>⚠️ 需要补充的信息</h4>

            <!-- 必须项 -->
            <div v-if="requiredFields.length > 0" class="field-group">
              <div class="group-label">
                <el-tag type="danger" size="small">必须</el-tag>
                <span>以下信息必须填写或明确跳过</span>
              </div>
              <div v-for="item in requiredFields" :key="item.field" class="missing-item required">
                <div class="missing-question">
                  <span class="missing-field-name">{{ item.field }}</span>
                  <span>{{ item.question }}</span>
                </div>
                <div class="missing-action">
                  <el-input
                    v-model="item.answer"
                    :placeholder="'请填写' + item.field"
                    size="small"
                    :disabled="stage === 'submitted'"
                  />
                  <el-button
                    v-if="stage !== 'submitted'"
                    text
                    size="small"
                    type="warning"
                    @click="skipField(item)"
                  >
                    跳过
                  </el-button>
                  <el-tag v-else-if="!item.answer" type="info" size="small">已跳过</el-tag>
                </div>
              </div>
            </div>

            <!-- 建议项 -->
            <div v-if="recommendedFields.length > 0" class="field-group">
              <div class="group-label">
                <el-tag type="warning" size="small">建议</el-tag>
                <span>有更好，没有也能继续</span>
              </div>
              <div v-for="item in recommendedFields" :key="item.field" class="missing-item recommended">
                <div class="missing-question">
                  <span class="missing-field-name">{{ item.field }}</span>
                  <span>{{ item.question }}</span>
                </div>
                <div class="missing-action">
                  <el-input
                    v-model="item.answer"
                    :placeholder="'请填写' + item.field"
                    size="small"
                    :disabled="stage === 'submitted'"
                  />
                  <el-button
                    v-if="stage !== 'submitted'"
                    text
                    size="small"
                    type="info"
                    @click="skipField(item)"
                  >
                    跳过
                  </el-button>
                  <el-tag v-else-if="!item.answer" type="info" size="small">已跳过</el-tag>
                </div>
              </div>
            </div>

            <!-- 可选项 -->
            <div v-if="optionalFields.length > 0" class="field-group">
              <div class="group-label">
                <el-tag size="small">可选</el-tag>
                <span>默认跳过，需要时可填写</span>
              </div>
              <div v-for="item in optionalFields" :key="item.field" class="missing-item optional">
                <div class="missing-question">
                  <span class="missing-field-name">{{ item.field }}</span>
                  <span>{{ item.question }}</span>
                </div>
                <div class="missing-action">
                  <el-input
                    v-model="item.answer"
                    :placeholder="'可选填写'"
                    size="small"
                    :disabled="stage === 'submitted'"
                  />
                </div>
              </div>
            </div>
          </div>

          <!-- 异常提醒 -->
          <div v-if="analysis.anomalies.length > 0" class="anomaly-section">
            <h4>🔍 异常提醒</h4>
            <div
              v-for="(item, idx) in analysis.anomalies"
              :key="idx"
              :class="['anomaly-item', item.severity]"
            >
              <el-tag :type="item.severity === 'error' ? 'danger' : 'warning'" size="small">
                {{ item.severity === 'error' ? '错误' : '警告' }}
              </el-tag>
              <div class="anomaly-body">
                <p class="anomaly-type">{{ item.type }}</p>
                <p class="anomaly-desc">{{ item.description }}</p>
                <p class="anomaly-suggest">建议：{{ item.suggestion }}</p>
              </div>
            </div>
          </div>

          <!-- 操作栏 -->
          <div v-if="stage === 'analyzed'" class="action-bar">
            <el-button @click="skipRecommended" size="large">
              跳过建议项
            </el-button>
            <el-button type="primary" @click="submitAnalysis" size="large">
              提交分析
            </el-button>
          </div>
        </el-card>

        <!-- 最终需求单 -->
        <el-card v-if="stage === 'submitted'" shadow="never" class="result-card">
          <template #header>
            <div class="result-header">
              <span class="card-title">📋 采购需求单</span>
              <el-tag :type="confidenceTagType" size="large">
                置信度 {{ confidence }}%
              </el-tag>
            </div>
          </template>
          <div class="requirement-sheet">
            <div class="sheet-row">
              <span class="sheet-label">需求类别</span>
              <span class="sheet-value">{{ analysis?.category }}</span>
            </div>
            <div class="sheet-row">
              <span class="sheet-label">需求描述</span>
              <span class="sheet-value">{{ queryText }}</span>
            </div>
            <div v-for="item in allFieldsWithAnswers" :key="item.field" class="sheet-row">
              <span class="sheet-label">{{ item.field }}</span>
              <span :class="['sheet-value', !item.answer ? 'skipped' : '']">
                {{ item.answer || '未提供' }}
              </span>
            </div>
            <div v-if="analysis && analysis.anomalies.length > 0" class="sheet-row anomaly">
              <span class="sheet-label">异常提醒</span>
              <span class="sheet-value">
                <span v-for="(a, idx) in analysis.anomalies" :key="idx" class="anomaly-tag">
                  <el-tag :type="a.severity === 'error' ? 'danger' : 'warning'" size="small">
                    {{ a.description }}
                  </el-tag>
                </span>
              </span>
            </div>
          </div>
          <div class="sheet-tip">
            <el-icon><InfoFilled /></el-icon>
            <span v-if="confidence >= 80">信息较完整，可以提交询价。</span>
            <span v-else-if="confidence >= 50">部分信息缺失，提交后审批环节可能要求补充。</span>
            <span v-else>关键信息不足，建议补充后再提交。</span>
          </div>
          <div class="action-bar">
            <el-button @click="resetAll" size="large">重新分析</el-button>
            <el-button type="primary" size="large" @click="handleFinalSubmit">
              确认提交
            </el-button>
          </div>
        </el-card>
      </div>

      <!-- 右侧数据面板 -->
      <div class="side-panel">
        <!-- 操作栏：新建分析 + 锁定状态 -->
        <el-card v-if="stage !== 'idle'" shadow="never" class="data-card">
          <div class="action-panel">
            <el-button v-if="isLocked" type="success" @click="newAnalysis" style="width:100%">
              ➕ 新建分析
            </el-button>
            <el-tag v-if="isLocked" type="info" size="small" style="margin-top:8px">
              当前会话已锁定，不可重复分析
            </el-tag>
            <el-tag v-if="saving" type="warning" size="small" style="margin-top:8px">
              保存中...
            </el-tag>
          </div>
        </el-card>

        <!-- 历史分析 -->
        <el-card shadow="never" class="data-card history-card">
          <template #header>
            <span class="card-title">📋 历史分析</span>
          </template>
          <div v-if="historyLoading" class="history-loading">加载中...</div>
          <div v-else-if="historyList.length === 0" class="history-empty">暂无历史记录</div>
          <div v-else class="history-list">
            <div
              v-for="item in historyList"
              :key="item.session_id"
              :class="['history-item', { active: item.session_id === sessionId }]"
              @click="loadHistoryItem(item)"
            >
              <div class="history-title">{{ item.query_text || item.title }}</div>
              <div class="history-meta">
                <el-tag :type="item.locked ? 'success' : 'warning'" size="small" effect="plain">
                  {{ item.locked ? '已完成' : '进行中' }}
                </el-tag>
                <span class="history-time">{{ formatTime(item.updated_at) }}</span>
              </div>
            </div>
          </div>
        </el-card>

        <!-- 库存状态 -->
        <el-card v-if="analysis && analysis.stock.length > 0" shadow="never" class="data-card">
          <template #header>
            <span class="card-title">📦 库存状态</span>
          </template>
          <div v-for="item in analysis.stock" :key="item.item_name" class="stock-item">
            <div class="stock-info">
              <span class="stock-name">{{ item.item_name }}</span>
              <el-tag
                :type="item.status === 'critical' ? 'danger' : item.status === 'low' ? 'warning' : 'success'"
                size="small"
                effect="plain"
              >
                {{ item.status === 'critical' ? '紧缺' : item.status === 'low' ? '偏低' : '充足' }}
              </el-tag>
            </div>
            <el-progress
              :percentage="Math.min(item.safety_stock > 0 ? (item.current_stock / item.safety_stock) * 100 : 100, 100)"
              :color="item.status === 'critical' ? '#ef4444' : item.status === 'low' ? '#f59e0b' : '#10b981'"
              :stroke-width="8"
            />
            <div class="stock-numbers">
              <span>库存 {{ item.current_stock }}</span>
              <span>安全库存 {{ item.safety_stock }}</span>
            </div>
          </div>
        </el-card>

        <!-- 预算状态 -->
        <el-card v-if="analysis && analysis.budget.budget_total > 0" shadow="never" class="data-card">
          <template #header>
            <span class="card-title">💰 预算状态</span>
          </template>
          <div class="budget-item">
            <div class="budget-header">
              <span>{{ analysis.budget.department }}</span>
              <el-tag
                :type="analysis.budget.status === 'available' ? 'success' : analysis.budget.status === 'insufficient' ? 'warning' : 'danger'"
                size="small"
              >
                {{ budgetStatusLabel(analysis.budget.status) }}
              </el-tag>
            </div>
            <el-progress
              :percentage="Math.min(analysis.budget.usage_rate, 100)"
              :color="analysis.budget.usage_rate > 90 ? '#ef4444' : analysis.budget.usage_rate > 70 ? '#f59e0b' : '#10b981'"
              :stroke-width="12"
            />
            <div class="budget-numbers">
              <span>已用 ¥{{ formatMoney(analysis.budget.budget_used) }}</span>
              <span>剩余 ¥{{ formatMoney(analysis.budget.budget_available) }}</span>
            </div>
          </div>
        </el-card>

        <!-- 无数据时的占位 -->
        <el-card v-if="!analysis && stage === 'idle'" shadow="never" class="data-card placeholder-card">
          <div class="placeholder-content">
            <p>输入需求描述后，库存和预算信息将在此展示</p>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 空状态 -->
    <div v-if="stage === 'idle' && !markdownContent" class="empty-state">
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
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { InfoFilled } from '@element-plus/icons-vue'
import { useSSE } from '@/composables/useSSE'
import { useAuthStore } from '@/stores/auth'
import {
  saveRequirementStateApi,
  getRequirementStateApi,
  getRequirementHistoryApi,
  lockRequirementApi,
} from '@/api/requirement'
import type { RequirementHistoryItem } from '@/api/requirement'
import type { StructuredAnalysisResult, MissingFieldItem } from '@/types/requirement'

const authStore = useAuthStore()
const { isStreaming, content, error: sseError, startStream, on: onSSE, abort } = useSSE()

const queryText = ref('')
const stage = ref<'idle' | 'streaming' | 'analyzed' | 'submitted'>('idle')
const analysis = ref<StructuredAnalysisResult | null>(null)
const markdownContent = ref('')
const showMarkdown = ref(false)
const sessionId = ref('')
const isLocked = ref(false)
const historyList = ref<RequirementHistoryItem[]>([])
const historyLoading = ref(false)
const saving = ref(false)

// 生成 session ID
function generateSessionId() {
  return 'sess_' + Math.random().toString(36).substring(2, 18)
}

// 注册 structured_data 事件处理
onSSE('structured_data', (raw: Record<string, unknown>) => {
  analysis.value = (raw.data || raw) as StructuredAnalysisResult
  stage.value = 'analyzed'
  showMarkdown.value = false
})

onUnmounted(() => {
  abort()
})

// ===== 状态持久化 =====

// 防抖保存（字段填写时触发）
let saveTimer: ReturnType<typeof setTimeout> | null = null
function debouncedSave() {
  if (saveTimer) clearTimeout(saveTimer)
  saveTimer = setTimeout(() => saveState(), 1000)
}

// 监听用户填写字段，防抖保存
watch(
  () => analysis.value?.missing_fields?.map(f => f.answer),
  () => {
    if (stage.value === 'analyzed') debouncedSave()
  },
  { deep: true }
)

async function saveState() {
  if (!sessionId.value || saving.value) return
  saving.value = true
  try {
    // 收集已填写的字段
    const filledFields: Record<string, string> = {}
    if (analysis.value?.missing_fields) {
      for (const f of analysis.value.missing_fields) {
        if (f.answer) filledFields[f.field] = f.answer
      }
    }
    await saveRequirementStateApi({
      session_id: sessionId.value,
      stage: stage.value,
      query_text: queryText.value,
      analysis: analysis.value as unknown as Record<string, unknown>,
      markdown_content: markdownContent.value,
      filled_fields: filledFields,
      locked: isLocked.value,
    })
  } catch (e) {
    console.error('保存需求分析状态失败:', e)
  } finally {
    saving.value = false
  }
}

async function loadState(sid: string) {
  try {
    const res = await getRequirementStateApi(sid)
    if (res && res.stage !== 'idle') {
      sessionId.value = sid
      stage.value = res.stage as typeof stage.value
      queryText.value = res.query_text || ''
      analysis.value = res.analysis as unknown as StructuredAnalysisResult
      markdownContent.value = res.markdown_content || ''
      isLocked.value = res.locked || false
      showMarkdown.value = !res.analysis
      // 恢复用户已填写的字段
      if (res.filled_fields && analysis.value?.missing_fields) {
        for (const f of analysis.value.missing_fields) {
          if (res.filled_fields[f.field]) {
            f.answer = res.filled_fields[f.field]
          }
        }
      }
    }
  } catch (e) {
    console.error('加载需求分析状态失败:', e)
  }
}

async function loadHistory() {
  historyLoading.value = true
  try {
    const res = await getRequirementHistoryApi(1, 50)
    historyList.value = res?.items || []
  } catch (e) {
    console.error('加载历史列表失败:', e)
  } finally {
    historyLoading.value = false
  }
}

async function loadHistoryItem(item: RequirementHistoryItem) {
  if (item.session_id === sessionId.value) return
  await loadState(item.session_id)
}

function newAnalysis() {
  sessionId.value = generateSessionId()
  stage.value = 'idle'
  analysis.value = null
  markdownContent.value = ''
  showMarkdown.value = false
  queryText.value = ''
  isLocked.value = false
}

onMounted(async () => {
  // 从 URL 或 localStorage 恢复 session
  const savedSid = localStorage.getItem('requirement_session_id')
  if (savedSid) {
    await loadState(savedSid)
  }
  if (!sessionId.value) {
    sessionId.value = generateSessionId()
  }
  await loadHistory()
})

// ===== 计算属性 =====

const pendingFields = computed(() =>
  (analysis.value?.missing_fields || []).filter(f => !f.answer)
)

const requiredFields = computed(() =>
  (analysis.value?.missing_fields || []).filter(f => f.level === 'required')
)

const recommendedFields = computed(() =>
  (analysis.value?.missing_fields || []).filter(f => f.level === 'recommended')
)

const optionalFields = computed(() =>
  (analysis.value?.missing_fields || []).filter(f => f.level === 'optional')
)

const allFieldsWithAnswers = computed(() =>
  analysis.value?.missing_fields || []
)

// 置信度计算：基础分 = 完整度，每跳过一个 required -15，recommended -5
const confidence = computed(() => {
  if (!analysis.value) return 0
  let score = analysis.value.completeness_score
  for (const f of analysis.value.missing_fields) {
    if (!f.answer) {
      score -= f.level === 'required' ? 15 : f.level === 'recommended' ? 5 : 0
    }
  }
  return Math.max(0, Math.min(100, score))
})

const confidenceTagType = computed(() => {
  if (confidence.value >= 80) return 'success'
  if (confidence.value >= 50) return 'warning'
  return 'danger'
})

// 简单 Markdown 渲染（粗略处理，仅用于展示）
const renderedMarkdown = computed(() => {
  let text = markdownContent.value
  // 标题
  text = text.replace(/^### (.+)$/gm, '<h4>$1</h4>')
  text = text.replace(/^## (.+)$/gm, '<h3>$1</h3>')
  // 加粗
  text = text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  // 列表项
  text = text.replace(/^- (.+)$/gm, '<li>$1</li>')
  text = text.replace(/^(\d+)\. (.+)$/gm, '<li>$2</li>')
  // 表格行（简化处理）
  text = text.replace(/\|(.+)\|/g, (match) => {
    if (match.includes('---')) return ''
    const cells = match.split('|').filter(Boolean).map(c => `<td>${c.trim()}</td>`).join('')
    return `<tr>${cells}</tr>`
  })
  // 换行
  text = text.replace(/\n/g, '<br/>')
  return text
})

// ===== 方法 =====

async function doAnalyze() {
  const text = queryText.value.trim()
  if (!text || stage.value === 'streaming' || stage.value === 'analyzed' || stage.value === 'submitted') return
  if (isLocked.value) {
    ElMessage.warning('当前会话已完成，请新建分析')
    return
  }

  stage.value = 'streaming'
  analysis.value = null
  markdownContent.value = ''
  showMarkdown.value = true

  // 保存 session ID 到 localStorage
  localStorage.setItem('requirement_session_id', sessionId.value)

  try {
    await startStream(
      '/api/v1/chat/stream',
      { message: text, intent: 'requirement' },
      authStore.accessToken
    )

    if (sseError.value) {
      ElMessage.error(sseError.value)
      stage.value = 'idle'
      return
    }

    markdownContent.value = content.value

    if (!analysis.value) {
      showMarkdown.value = true
      stage.value = 'idle'
      ElMessage.warning('未获取到结构化分析数据，请查看下方报告')
    } else {
      // 分析完成，保存状态
      await saveState()
      await loadHistory()
    }
  } catch (err: any) {
    ElMessage.error(err.message || '分析失败')
    stage.value = 'idle'
  }
}

function skipField(item: MissingFieldItem) {
  item.answer = '(已跳过)'
}

function skipRecommended() {
  if (!analysis.value) return
  for (const f of analysis.value.missing_fields) {
    if (f.level === 'recommended' && !f.answer) {
      f.answer = '(已跳过)'
    }
  }
}

async function submitAnalysis() {
  if (!analysis.value) return

  const unansweredRequired = analysis.value.missing_fields.filter(
    f => f.level === 'required' && !f.answer
  )
  if (unansweredRequired.length > 0) {
    ElMessage.warning(`请填写或跳过「${unansweredRequired[0].field}」`)
    return
  }

  stage.value = 'submitted'
  // 保存状态并锁定
  await saveState()
  try {
    await lockRequirementApi(sessionId.value)
    isLocked.value = true
  } catch (e) {
    console.error('锁定会话失败:', e)
  }
  await loadHistory()
  ElMessage.success('需求单已生成')
}

function resetAll() {
  newAnalysis()
}

function handleFinalSubmit() {
  ElMessage.success('需求单已提交，即将跳转到询价流程')
  // TODO: 对接后续询价/审批流程
}

function scoreColor(score: number): string {
  if (score >= 80) return '#10b981'
  if (score >= 60) return '#f59e0b'
  return '#ef4444'
}

function budgetStatusLabel(s: string): string {
  const map: Record<string, string> = { available: '充足', insufficient: '不足', exceeded: '超支' }
  return map[s] || s
}

function formatMoney(n: number): string {
  return n.toLocaleString('zh-CN')
}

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

.main-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.side-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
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

// ===== 流式 Markdown =====
.stream-card {
  .stream-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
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

// ===== 分析卡片 =====
.analysis-card {
  .analysis-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
}

.completeness {
  padding: 12px 0;

  .completeness-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;

    .label { font-size: 14px; font-weight: 500; color: #374151; }
    .score { font-size: 20px; font-weight: 700; color: #0F3B3E; }
  }
}

.summary-section {
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
  margin-bottom: 16px;

  p { margin: 0; font-size: 14px; color: #374151; line-height: 1.6; }
}

.identified-section, .missing-section, .anomaly-section {
  margin-top: 16px;

  h4 { font-size: 15px; color: #0F3B3E; margin: 0 0 12px; }
}

.field-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

// ===== 缺失字段表单 =====
.field-group {
  margin-bottom: 16px;

  .group-label {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
    font-size: 13px;
    color: #6b7280;
  }
}

.missing-item {
  padding: 12px;
  border-radius: 8px;
  margin-bottom: 8px;
  border: 1px solid #e5e7eb;

  &.required { border-left: 3px solid #ef4444; background: #fef2f2; }
  &.recommended { border-left: 3px solid #f59e0b; background: #fffbeb; }
  &.optional { border-left: 3px solid #d1d5db; background: #f9fafb; }

  .missing-question {
    margin-bottom: 8px;
    font-size: 13px;
    color: #374151;

    .missing-field-name {
      font-weight: 600;
      color: #0F3B3E;
      margin-right: 8px;
    }
  }

  .missing-action {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

// ===== 异常 =====
.anomaly-item {
  padding: 10px 12px;
  border-radius: 8px;
  margin-bottom: 8px;
  border: 1px solid #e5e7eb;

  &.error { border-color: #fecaca; background: #fef2f2; }
  &.warning { border-color: #fde68a; background: #fffbeb; }

  .anomaly-body { margin-top: 6px; }
  .anomaly-type { margin: 0; font-size: 13px; font-weight: 600; color: #374151; }
  .anomaly-desc { margin: 4px 0 0; font-size: 13px; color: #374151; }
  .anomaly-suggest { margin: 4px 0 0; font-size: 12px; color: #6b7280; }
}

// ===== 操作栏 =====
.action-bar {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid #f3f4f6;
}

// ===== 需求单 =====
.result-card {
  .result-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
}

.requirement-sheet {
  .sheet-row {
    display: flex;
    padding: 10px 0;
    border-bottom: 1px solid #f3f4f6;
    font-size: 14px;

    &:last-child { border-bottom: none; }

    .sheet-label {
      width: 100px;
      flex-shrink: 0;
      font-weight: 500;
      color: #6b7280;
    }

    .sheet-value {
      flex: 1;
      color: #111827;

      &.skipped { color: #9ca3af; font-style: italic; }
    }

    &.anomaly .sheet-value {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }
  }
}

.sheet-tip {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 12px;
  padding: 10px 12px;
  background: #f0f9ff;
  border-radius: 8px;
  font-size: 13px;
  color: #0369a1;
}

// ===== 数据面板 =====
.data-card {
  .stock-item {
    padding: 12px 0;
    border-bottom: 1px solid #f3f4f6;

    &:last-child { border-bottom: none; }

    .stock-info {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 6px;

      .stock-name { font-size: 14px; font-weight: 500; color: #374151; }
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
}

.placeholder-card {
  .placeholder-content {
    text-align: center;
    padding: 20px 0;
    color: #9ca3af;
    font-size: 13px;
  }
}

// ===== 空状态 =====
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 0;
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

// ===== 历史分析 =====
.history-card {
  :deep(.el-card__header) {
    padding: 12px 16px;
  }
}

.history-loading, .history-empty {
  text-align: center;
  padding: 16px 0;
  color: #9ca3af;
  font-size: 13px;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 400px;
  overflow-y: auto;
}

.history-item {
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid #e5e7eb;
  cursor: pointer;
  transition: all 0.2s;

  &:hover {
    border-color: #0F3B3E;
    background: #f9fafb;
  }

  &.active {
    border-color: #0F3B3E;
    background: #E7EBEB;
  }

  .history-title {
    font-size: 13px;
    color: #374151;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .history-meta {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 6px;

    .history-time {
      font-size: 12px;
      color: #9ca3af;
    }
  }
}

.action-panel {
  text-align: center;
  padding: 4px 0;
}
</style>
