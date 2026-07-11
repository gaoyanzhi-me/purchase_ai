<template>
  <div class="requirement-view">
    <!-- 输入区（可折叠） -->
    <el-card shadow="never" class="collapsible-card">
      <template #header>
        <div class="collapse-header" @click="collapsed.input = !collapsed.input">
          <span class="card-title">需求描述</span>
          <el-icon class="collapse-arrow" :class="{ collapsed: collapsed.input }"><ArrowDown /></el-icon>
        </div>
      </template>
      <div v-show="!collapsed.input" class="collapse-body">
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
      </div>
    </el-card>

    <!-- 流式 Markdown 展示（可折叠） -->
    <el-card v-if="markdownContent" shadow="never" class="collapsible-card">
      <template #header>
        <div class="collapse-header" @click="collapsed.markdown = !collapsed.markdown">
          <span class="card-title">AI 分析报告</span>
          <el-icon class="collapse-arrow" :class="{ collapsed: collapsed.markdown }"><ArrowDown /></el-icon>
        </div>
      </template>
      <div v-show="!collapsed.markdown" class="collapse-body markdown-body" v-html="renderedMarkdown"></div>
    </el-card>

    <!-- 结构化分析卡片（可折叠） -->
    <el-card v-if="analysis" shadow="never" class="collapsible-card">
      <template #header>
        <div class="collapse-header" @click="collapsed.analysis = !collapsed.analysis">
          <span class="card-title">需求分析结果</span>
          <div class="collapse-header-right">
            <el-tag :type="analysis.is_clear ? 'success' : 'warning'" size="large">
              {{ analysis.is_clear ? '需求清晰' : '需要补充' }}
            </el-tag>
            <el-icon class="collapse-arrow" :class="{ collapsed: collapsed.analysis }"><ArrowDown /></el-icon>
          </div>
        </div>
      </template>
      <div v-show="!collapsed.analysis" class="collapse-body">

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

      <!-- 库存状态（内联） -->
      <div v-if="analysis.stock.length > 0" class="inline-data-section">
        <h4>📦 库存状态</h4>
        <div class="inline-data-grid">
          <div v-for="item in analysis.stock" :key="item.item_name" class="inline-stock-item">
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
        </div>
      </div>

      <!-- 预算状态（内联） -->
      <div v-if="analysis.budget.budget_total > 0" class="inline-data-section">
        <h4>💰 预算状态</h4>
        <div class="inline-budget">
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
      </div><!-- /collapse-body -->
    </el-card>

    <!-- 最终需求单（可折叠） -->
    <el-card v-if="stage === 'submitted'" shadow="never" class="collapsible-card">
      <template #header>
        <div class="collapse-header" @click="collapsed.result = !collapsed.result">
          <span class="card-title">📋 {{ isFinal ? '采购需求报告' : '采购需求单' }}</span>
          <div class="collapse-header-right">
            <el-tag v-if="isFinal" type="success" size="large">已完成</el-tag>
            <el-tag :type="confidenceTagType" size="large">
              置信度 {{ confidence }}%
            </el-tag>
            <el-icon class="collapse-arrow" :class="{ collapsed: collapsed.result }"><ArrowDown /></el-icon>
          </div>
        </div>
      </template>
      <div v-show="!collapsed.result" class="collapse-body">
      <div :class="['requirement-sheet', { finalized: isFinal }]">
        <div class="sheet-row">
          <span class="sheet-label">需求类别</span>
          <span class="sheet-value">{{ analysis?.category }}</span>
        </div>
        <div class="sheet-row">
          <span class="sheet-label">需求描述</span>
          <span class="sheet-value">{{ queryText }}</span>
        </div>
        <div v-for="item in allFieldsWithAnswers" :key="item.field" class="sheet-row">
          <span class="sheet-label">{{ getFieldLabel(item.field) }}</span>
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
      <div v-if="!isFinal" class="action-bar">
        <el-button @click="resetAll" size="large">重新分析</el-button>
        <el-button type="primary" size="large" @click="handleFinalSubmit">
          确认提交
        </el-button>
      </div>
      <div v-else class="final-status">
        <el-tag type="success" size="large">✅ 已确认提交</el-tag>
      </div>
      </div><!-- /collapse-body -->
    </el-card>

    <!-- 锁定状态提示 -->
    <el-card v-if="isLocked && stage === 'submitted'" shadow="never" class="locked-card">
      <div class="locked-content">
        <el-button type="success" @click="newAnalysis" size="large">
          ➕ 新建分析
        </el-button>
        <el-tag type="info" size="small">当前会话已锁定，不可重复分析</el-tag>
      </div>
    </el-card>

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
import { InfoFilled, ArrowDown } from '@element-plus/icons-vue'
import { useSSE } from '@/composables/useSSE'
import { useAuthStore } from '@/stores/auth'
import { useRequirementStore } from '@/stores/requirement'
import {
  saveRequirementStateApi,
  getRequirementStateApi,
  lockRequirementApi,
} from '@/api/requirement'
import type { StructuredAnalysisResult, MissingFieldItem } from '@/types/requirement'

const authStore = useAuthStore()
const reqStore = useRequirementStore()
const { content, error: sseError, startStream, on: onSSE, abort } = useSSE()

const queryText = ref('')
const stage = ref<'idle' | 'streaming' | 'analyzed' | 'submitted'>('idle')
const analysis = ref<StructuredAnalysisResult | null>(null)
const markdownContent = ref('')
const showMarkdown = ref(false)
const sessionId = ref('')
const isLocked = ref(false)
const saving = ref(false)

// 各区块折叠状态
const collapsed = ref({
  input: false,
  markdown: true,
  analysis: false,
  result: false,
})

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

// 监听 store 中 currentSessionId 变化（从历史面板选择）
watch(() => reqStore.currentSessionId, async (newId) => {
  if (newId && newId !== sessionId.value) {
    await loadState(newId)
  } else if (!newId) {
    // 新建分析
    newAnalysis()
  }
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
      queryText.value = res.query_text || ''
      analysis.value = res.analysis as unknown as StructuredAnalysisResult
      markdownContent.value = res.markdown_content || ''
      isLocked.value = res.locked || false
      showMarkdown.value = !res.analysis
      // 已锁定的会话统一显示为 submitted（最终报告）
      stage.value = res.locked ? 'submitted' : (res.stage as typeof stage.value)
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

function newAnalysis() {
  sessionId.value = generateSessionId()
  stage.value = 'idle'
  analysis.value = null
  markdownContent.value = ''
  showMarkdown.value = false
  queryText.value = ''
  isLocked.value = false
  reqStore.setCurrentSessionId('')
}

onMounted(async () => {
  // 从 localStorage 恢复 session
  const savedSid = localStorage.getItem('requirement_session_id')
  if (savedSid) {
    await loadState(savedSid)
    reqStore.setCurrentSessionId(savedSid)
  }
  if (!sessionId.value) {
    sessionId.value = generateSessionId()
  }
})

// ===== 计算属性 =====

const isFinal = computed(() => stage.value === 'submitted' && isLocked.value)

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

// 置信度计算：基础分 + 填充率提升 - 跳过扣分
const confidence = computed(() => {
  // 依赖 stage 确保切换到 submitted 时重新计算
  void stage.value
  if (!analysis.value) return 0
  const base = analysis.value.completeness_score
  const fields = analysis.value.missing_fields
  if (fields.length === 0) return base

  // 计算填充率提升：按权重统计已填写比例
  let filledWeight = 0, totalWeight = 0
  let penalty = 0
  for (const f of fields) {
    const w = f.level === 'required' ? 3 : f.level === 'recommended' ? 2 : 1
    totalWeight += w
    if (f.answer) {
      filledWeight += w
    } else {
      penalty += f.level === 'required' ? 15 : f.level === 'recommended' ? 5 : 0
    }
  }
  // 填充率提升最多补足到 100
  const fillRate = totalWeight > 0 ? filledWeight / totalWeight : 0
  const boost = Math.round((100 - base) * fillRate)
  return Math.max(0, Math.min(100, base + boost - penalty))
})

const confidenceTagType = computed(() => {
  if (confidence.value >= 80) return 'success'
  if (confidence.value >= 50) return 'warning'
  return 'danger'
})

// 字段中文标签映射（LLM 输出的 field key → 中文显示名）
const fieldLabelMap: Record<string, string> = {
  delivery_date: '交付时间',
  warranty: '保修期限',
  installation: '安装服务',
  quantity: '采购数量',
  budget: '预算金额',
  specification: '规格型号',
  supplier: '供应商偏好',
  quality_standard: '质量标准',
  after_sales: '售后服务',
  unit_price: '单价',
  brand: '品牌要求',
  model: '型号要求',
  material: '材质要求',
  color: '颜色要求',
  size: '尺寸要求',
  weight: '重量要求',
  packaging: '包装要求',
  transport: '运输要求',
  payment_method: '付款方式',
  delivery_location: '交付地点',
  acceptance_criteria: '验收标准',
  technical_requirement: '技术要求',
}

function getFieldLabel(field: string): string {
  return fieldLabelMap[field] || field
}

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
  reqStore.setCurrentSessionId(sessionId.value)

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
      // 分析完成，保存状态并刷新历史
      await saveState()
      await reqStore.loadHistory()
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
    ElMessage.warning(`请填写或跳过「${getFieldLabel(unansweredRequired[0].field)}」`)
    return
  }

  // 进入预览阶段（显示需求单 + 操作按钮，尚未锁定）
  stage.value = 'submitted'
  await saveState()
  ElMessage.success('需求单已生成，请确认信息后提交')
}

function resetAll() {
  newAnalysis()
}

async function handleFinalSubmit() {
  // 锁定会话，保存最终状态
  await saveState()
  try {
    await lockRequirementApi(sessionId.value)
    isLocked.value = true
  } catch (e) {
    console.error('锁定会话失败:', e)
  }
  await reqStore.loadHistory()
  ElMessage.success('需求单已确认提交')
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
</script>

<style scoped lang="scss">
.requirement-view {
  padding: 24px;
  height: 100%;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

// ===== 可折叠卡片 =====
.collapsible-card {
  :deep(.el-card__header) {
    padding: 0;
  }

  :deep(.el-card__body) {
    padding: 0;
  }
}

.collapse-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  cursor: pointer;
  user-select: none;
  transition: background 0.15s;

  &:hover {
    background: #f9fafb;
  }
}

.collapse-header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.collapse-arrow {
  font-size: 14px;
  color: #9ca3af;
  transition: transform 0.25s;

  &.collapsed {
    transform: rotate(-90deg);
  }
}

.collapse-body {
  padding: 0 20px 20px;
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

.identified-section, .missing-section, .anomaly-section, .inline-data-section {
  margin-top: 16px;

  h4 { font-size: 15px; color: #0F3B3E; margin: 0 0 12px; }
}

.field-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

// ===== 内联数据（库存/预算） =====
.inline-data-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 12px;
}

.inline-stock-item {
  padding: 12px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;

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

.inline-budget {
  padding: 12px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;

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
.final-status {
  display: flex;
  justify-content: center;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid #f3f4f6;
}

.requirement-sheet.finalized {
  .sheet-row .sheet-label {
    color: #0F3B3E;
    font-weight: 600;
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

// ===== 锁定状态 =====
.locked-card {
  .locked-content {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 16px;
    padding: 8px 0;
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
</style>
