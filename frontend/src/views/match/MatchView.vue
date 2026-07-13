<template>
  <div class="match-view">
    <div class="page-header">
      <div class="header-content">
        <h2>
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#0F3B3E" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle;margin-right:8px">
            <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/>
            <polyline points="14 2 14 8 20 8"/>
            <line x1="16" y1="13" x2="8" y2="13"/>
            <line x1="16" y1="17" x2="8" y2="17"/>
            <polyline points="10 9 9 9 8 9"/>
          </svg>
          三单匹配
        </h2>
        <p>上传合同、采购订单、发票，AI 自动提取字段并完成四维比对</p>
      </div>
    </div>

    <el-tabs v-model="activeTab" class="match-tabs">
      <!-- 上传匹配 -->
      <el-tab-pane label="上传匹配" name="upload">
        <div class="upload-section">
          <el-card shadow="never" class="upload-card">
            <template #header>
              <span class="card-title">上传三份单据</span>
            </template>
            <div class="upload-grid">
              <div class="upload-item">
                <div class="upload-label">合同</div>
                <el-upload
                  ref="contractUploadRef"
                  class="upload-box"
                  drag
                  :auto-upload="false"
                  :limit="1"
                  :on-exceed="(files: any) => handleExceed('contract', contractUploadRef, files)"
                  :on-change="(f: any) => handleFileChange('contract', f)"
                  :on-remove="() => handleRemove('contract')"
                  accept=".pdf,.jpg,.jpeg,.png"
                >
                  <el-icon class="upload-icon"><UploadFilled /></el-icon>
                  <div class="upload-text">
                    <span v-if="files.contract">{{ files.contract.name }}</span>
                    <span v-else>拖拽或点击上传合同</span>
                  </div>
                </el-upload>
              </div>
              <div class="upload-item">
                <div class="upload-label">采购订单</div>
                <el-upload
                  ref="poUploadRef"
                  class="upload-box"
                  drag
                  :auto-upload="false"
                  :limit="1"
                  :on-exceed="(files: any) => handleExceed('po', poUploadRef, files)"
                  :on-change="(f: any) => handleFileChange('po', f)"
                  :on-remove="() => handleRemove('po')"
                  accept=".pdf,.jpg,.jpeg,.png"
                >
                  <el-icon class="upload-icon"><UploadFilled /></el-icon>
                  <div class="upload-text">
                    <span v-if="files.po">{{ files.po.name }}</span>
                    <span v-else>拖拽或点击上传采购订单</span>
                  </div>
                </el-upload>
              </div>
              <div class="upload-item">
                <div class="upload-label">发票</div>
                <el-upload
                  ref="invoiceUploadRef"
                  class="upload-box"
                  drag
                  :auto-upload="false"
                  :limit="1"
                  :on-exceed="(files: any) => handleExceed('invoice', invoiceUploadRef, files)"
                  :on-change="(f: any) => handleFileChange('invoice', f)"
                  :on-remove="() => handleRemove('invoice')"
                  accept=".pdf,.jpg,.jpeg,.png"
                >
                  <el-icon class="upload-icon"><UploadFilled /></el-icon>
                  <div class="upload-text">
                    <span v-if="files.invoice">{{ files.invoice.name }}</span>
                    <span v-else>拖拽或点击上传发票</span>
                  </div>
                </el-upload>
              </div>
            </div>
            <div class="upload-actions">
              <el-button
                type="primary"
                size="large"
                :loading="matching"
                :disabled="!canMatch || matchCount >= MAX_MATCHES"
                @click="doMatch"
              >
                {{ matching ? 'AI 解析匹配中...' : '开始匹配' }}
              </el-button>
              <div class="match-count-tip" v-if="sessionId">
                本次会话已匹配 {{ matchCount }}/{{ MAX_MATCHES }} 次
              </div>
            </div>
          </el-card>

          <!-- 匹配结果 -->
          <el-card v-if="matchResult" shadow="never" class="result-card">
            <template #header>
              <div class="result-header">
                <span class="card-title">匹配结果</span>
                <div class="result-actions">
                  <el-button type="primary" size="small" @click="showReport">
                    <el-icon><Document /></el-icon>
                    查看报告
                  </el-button>
                  <el-button type="success" size="small" @click="downloadCurrentReport">
                    <el-icon><Download /></el-icon>
                    下载PDF
                  </el-button>
                </div>
              </div>
            </template>
            <div class="result-body">
              <div class="score-section">
                <div class="score-circle">
                  <el-progress
                    type="dashboard"
                    :percentage="Math.round(matchResult.overall_score * 100)"
                    :color="scoreColor(Math.round(matchResult.overall_score * 100))"
                    :width="140"
                  >
                    <template #default="{ percentage }">
                      <span class="score-value">{{ percentage }}%</span>
                    </template>
                  </el-progress>
                </div>
                <div class="score-details">
                  <div class="detail-item">
                    <span class="detail-label">批次号</span>
                    <span class="detail-value">{{ matchResult.batch_no }}</span>
                  </div>
                  <div class="detail-item">
                    <span class="detail-label">匹配等级</span>
                    <el-tag :type="matchResult.severity === 'OK' ? 'success' : matchResult.severity === 'Warning' ? 'warning' : 'danger'" size="small">
                      {{ matchLevelLabel(matchResult.match_level) }}
                    </el-tag>
                  </div>
                  <div class="detail-item">
                    <span class="detail-label">差异数量</span>
                    <span class="detail-value">{{ matchResult.discrepancy_count }} 项</span>
                  </div>
                  <div class="detail-item">
                    <span class="detail-label">严重程度</span>
                    <el-tag :type="matchResult.severity === 'OK' ? 'success' : matchResult.severity === 'Warning' ? 'warning' : 'danger'" size="small">
                      {{ matchResult.severity }}
                    </el-tag>
                  </div>
                </div>
              </div>
              <div v-if="matchResult.suggested_actions && matchResult.suggested_actions.length > 0" class="actions-section">
                <h4>建议操作</h4>
                <ul>
                  <li v-for="(action, idx) in matchResult.suggested_actions" :key="idx">{{ action }}</li>
                </ul>
              </div>
            </div>
          </el-card>

          <!-- 报告弹窗 -->
          <el-dialog
            v-model="reportVisible"
            title="匹配报告"
            width="900px"
            destroy-on-close
          >
            <div class="report-dialog-content">
              <div class="report-toolbar">
                <el-button type="primary" @click="downloadCurrentReport">
                  <el-icon><Download /></el-icon>
                  下载PDF报告
                </el-button>
              </div>
              <div class="report-body" v-html="renderReport(matchResult?.detailed_report || '')" />
            </div>
          </el-dialog>
        </div>
      </el-tab-pane>

      <!-- 历史记录 -->
      <el-tab-pane label="历史记录" name="history">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <div>
                <span class="card-title">匹配历史</span>
                <span v-if="sessionId" class="session-info">
                  当前会话已匹配 {{ matchCount }}/{{ MAX_MATCHES }} 次
                </span>
                <span v-else class="session-info">
                  显示所有会话的匹配记录
                </span>
              </div>
              <el-button text type="primary" @click="fetchHistory">
                <el-icon><Refresh /></el-icon>
                刷新
              </el-button>
            </div>
          </template>
          <el-table :data="historyItems" stripe v-loading="historyLoading" empty-text="暂无匹配记录">
            <el-table-column prop="batch_no" label="批次号" min-width="160" />
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.status === 'completed' ? 'success' : 'warning'" size="small">
                  {{ row.status === 'completed' ? '已完成' : row.status }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="匹配等级" width="120">
              <template #default="{ row }">
                <el-tag
                  :type="row.match_level === '完全匹配' ? 'success' : row.match_level === '轻微差异' ? 'warning' : 'danger'"
                  size="small"
                >
                  {{ matchLevelLabel(row.match_level) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="匹配得分" width="120">
              <template #default="{ row }">
                <span :style="{ color: scoreColor(Math.round(row.overall_score * 100)), fontWeight: 600 }">
                  {{ Math.round(row.overall_score * 100) }}%
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="170">
              <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="180" fixed="right">
              <template #default="{ row }">
                <el-button text type="primary" size="small" @click="viewDetail(row.batch_no)">详情</el-button>
                <el-button
                  v-if="row.report_url"
                  text
                  type="success"
                  size="small"
                  @click="downloadReport()"
                >
                  报告
                </el-button>
                <el-button
                  text
                  type="danger"
                  size="small"
                  @click="handleDelete(row.batch_no)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
          <div class="pagination-wrapper" v-if="historyTotal > 0">
            <el-pagination
              v-model:current-page="historyPage"
              :page-size="historyPageSize"
              :total="historyTotal"
              layout="prev, pager, next"
              @current-change="fetchHistory"
            />
          </div>
        </el-card>
      </el-tab-pane>
    </el-tabs>

    <!-- 详情弹窗 -->
    <el-dialog
      v-model="detailVisible"
      title="三单匹配详情"
      width="900px"
      destroy-on-close
    >
      <div v-if="detailData" class="detail-content">
        <!-- 匹配结果概览 -->
        <div class="detail-header">
          <div class="detail-score">
            <el-progress
              type="dashboard"
              :percentage="Math.round(detailData.overall_score * 100)"
              :color="scoreColor(Math.round(detailData.overall_score * 100))"
              :width="100"
            >
              <template #default="{ percentage }">
                <span class="score-value">{{ percentage }}%</span>
              </template>
            </el-progress>
          </div>
          <div class="detail-info">
            <h3>
              <el-tag
                :type="detailData.severity === 'OK' ? 'success' : detailData.severity === 'Warning' ? 'warning' : 'danger'"
                size="large"
              >
                {{ detailData.match_level }}
              </el-tag>
            </h3>
            <p>批次号：{{ detailData.batch_no }}</p>
            <p>差异数量：{{ detailData.discrepancies?.length || 0 }}项</p>
          </div>
          <div class="detail-actions">
            <el-button type="primary" @click="downloadReport">
              <el-icon><Download /></el-icon>
              下载报告
            </el-button>
          </div>
        </div>

        <!-- 匹配维度详情 -->
        <h4>各维度匹配情况</h4>
        <el-table :data="dimensionRows" border stripe>
          <el-table-column prop="name" label="维度" width="120" />
          <el-table-column prop="weight" label="权重" width="80">
            <template #default="{ row }">{{ row.weight }}%</template>
          </el-table-column>
          <el-table-column prop="score" label="得分" width="80">
            <template #default="{ row }">{{ row.score }}%</template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="row.status === 'ok' ? 'success' : row.status === 'warning' ? 'warning' : 'danger'" size="small">
                {{ row.status === 'ok' ? '正常' : row.status === 'warning' ? '警告' : '异常' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="detail" label="说明" min-width="200" />
        </el-table>

        <!-- 差异明细 -->
        <h4 v-if="detailData.discrepancies && detailData.discrepancies.length > 0">差异明细</h4>
        <div v-for="(disc, idx) in detailData.discrepancies" :key="idx" class="discrepancy-item">
          <el-alert
            :title="`${disc.dimension} - ${disc.severity === 'critical' ? '严重' : '警告'}`"
            :description="disc.detail || disc.description"
            :type="disc.severity === 'critical' ? 'error' : 'warning'"
            show-icon
            :closable="false"
          />
        </div>
        <div v-if="!detailData.discrepancies || detailData.discrepancies.length === 0" class="no-discrepancy">
          <el-result icon="success" title="匹配成功" sub-title="三方数据完全一致，无差异项" />
        </div>

        <!-- 报告内容 -->
        <h4 v-if="detailData.report_content">详细报告</h4>
        <div v-if="detailData.report_content" class="report-content" v-html="renderReport(detailData.report_content)" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onActivated, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled, Download, Refresh, Delete, Document } from '@element-plus/icons-vue'
import {
  getMatchHistoryApi,
  getMatchDetailApi,
  uploadMatchFilesApi,
  deleteMatchApi,
  type MatchBatchItem,
  type MatchUploadResult,
  type MatchDetailResponse,
} from '@/api/match'
import { saveMessageApi } from '@/api/message'
import { createSessionApi } from '@/api/session'
import { useChatStore } from '@/stores/chat'
import { exportMarkdownToPdf } from '@/utils/pdf'

const route = useRoute()
const router = useRouter()
const chatStore = useChatStore()

const activeTab = ref('upload')
const matching = ref(false)

// Upload refs
const contractUploadRef = ref()
const poUploadRef = ref()
const invoiceUploadRef = ref()

// Upload
const files = reactive<{ contract: File | null; po: File | null; invoice: File | null }>({
  contract: null, po: null, invoice: null,
})

const matchResult = ref<MatchUploadResult | null>(null)
const reportVisible = ref(false)

const canMatch = computed(() => files.contract && files.po && files.invoice)

function showReport() {
  reportVisible.value = true
}

async function downloadCurrentReport() {
  if (!matchResult.value?.detailed_report) {
    ElMessage.warning('报告内容不存在')
    return
  }

  try {
    ElMessage.info('正在生成PDF，请稍候...')
    const filename = `三单匹配报告_${matchResult.value.batch_no}.pdf`
    await exportMarkdownToPdf(matchResult.value.detailed_report, filename)
    ElMessage.success('PDF下载成功')
  } catch (err: any) {
    ElMessage.error('PDF生成失败: ' + (err.message || '未知错误'))
  }
}

function handleFileChange(type: 'contract' | 'po' | 'invoice', file: any) {
  files[type] = file.raw
}

function handleExceed(type: 'contract' | 'po' | 'invoice', uploadRef: any, newFiles: any) {
  // 超出限制时（替换文件）：清除旧文件，添加新文件
  const upload = uploadRef?.$el?.querySelector?.('.el-upload')?.__vue__ || uploadRef
  if (uploadRef?.clearFiles) {
    uploadRef.clearFiles()
  }
  files[type] = null
  // 延迟添加新文件，确保旧文件已清除
  nextTick(() => {
    const rawFile = Array.isArray(newFiles) ? newFiles[0] : newFiles
    if (rawFile) {
      files[type] = rawFile.raw || rawFile
      if (uploadRef?.handleStart) {
        uploadRef.handleStart(rawFile)
      }
    }
  })
}

function handleRemove(type: 'contract' | 'po' | 'invoice') {
  files[type] = null
}

const sessionId = ref('')
const matchCount = ref(0)
const MAX_MATCHES = 5

async function doMatch() {
  if (!files.contract || !files.po || !files.invoice) return

  // 检查匹配次数限制
  if (matchCount.value >= MAX_MATCHES) {
    ElMessage.warning(`单次会话最多进行${MAX_MATCHES}次匹配，请新建会话`)
    return
  }

  matching.value = true
  matchResult.value = null

  try {
    // 创建会话（如果不存在）
    if (!sessionId.value) {
      const sessionRes = await createSessionApi({
        title: `三单匹配-${files.contract.name}`,
        category: 'match',
      })
      sessionId.value = sessionRes.session_id
      matchCount.value = 0
      // 保存 session ID 到 localStorage（仅在创建成功后）
      localStorage.setItem('match_session_id', sessionId.value)
      chatStore.currentSessionId = sessionId.value
    }

    // 保存用户消息
    const userContent = `上传三份文件进行匹配：\n- 合同：${files.contract.name}\n- 采购订单：${files.po.name}\n- 发票：${files.invoice.name}`
    await saveMessageApi({
      session_id: sessionId.value,
      role: 'user',
      content: userContent,
    })

    // 执行匹配
    const result = await uploadMatchFilesApi(files.contract, files.po, files.invoice, sessionId.value)
    matchResult.value = result
    matchCount.value++

    // 保存 assistant 消息（包含详细报告）
    const reportContent = result.detailed_report || `匹配完成：${result.match_level}，得分 ${Math.round(result.overall_score * 100)}%`
    await saveMessageApi({
      session_id: sessionId.value,
      role: 'assistant',
      content: reportContent,
      result_data: result as unknown as Record<string, unknown>,
    })

    ElMessage.success('匹配完成')
    fetchHistory()
  } catch (err: any) {
    const msg = err.message || '匹配失败'
    // 包含换行或多行内容的消息用弹窗展示，否则用 toast
    if (msg.includes('\n') || msg.length > 50) {
      ElMessageBox.alert(msg.replace(/\n/g, '<br/>'), '匹配失败', {
        type: 'error',
        confirmButtonText: '我知道了',
        dangerouslyUseHTMLString: true,
      })
    } else {
      ElMessage.error(msg)
    }
  } finally {
    matching.value = false
  }
}

// History
const historyItems = ref<MatchBatchItem[]>([])
const historyLoading = ref(false)
const historyPage = ref(1)
const historyPageSize = 20
const historyTotal = ref(0)

async function fetchHistory() {
  historyLoading.value = true
  try {
    // 如果有 sessionId，只加载该session的匹配历史
    const res = await getMatchHistoryApi(historyPage.value, historyPageSize, sessionId.value || undefined)
    historyItems.value = res.items
    historyTotal.value = res.total
  } catch (err: any) {
    ElMessage.error(err.message || '获取历史记录失败')
  } finally {
    historyLoading.value = false
  }
}

// Delete
async function handleDelete(batchNo: string) {
  try {
    await ElMessageBox.confirm(
      '确定要删除这条匹配记录吗？删除后无法恢复。',
      '确认删除',
      { type: 'warning' }
    )

    await deleteMatchApi(batchNo)
    ElMessage.success('删除成功')
    // 更新匹配次数
    if (matchCount.value > 0) matchCount.value--
    // 如果当前页删除后为空且不是第一页，回退一页
    if (historyItems.value.length === 1 && historyPage.value > 1) {
      historyPage.value--
    }
    fetchHistory()
  } catch (err: any) {
    if (err !== 'cancel') {
      ElMessage.error(err.message || '删除失败')
    }
  }
}

// Detail
const detailVisible = ref(false)
const detailData = ref<MatchDetailResponse | null>(null)

// 维度行数据（用于详情表格）
const dimensionRows = computed(() => {
  if (!detailData.value) return []

  // 根据差异明细计算各维度状态
  const discrepancies = detailData.value.discrepancies || []
  const dims = [
    { key: '价格', name: '价格匹配', weight: 35 },
    { key: '数量', name: '数量匹配', weight: 25 },
    { key: '物料', name: '物料匹配', weight: 25 },
    { key: '日期', name: '日期匹配', weight: 15 },
  ]

  return dims.map(dim => {
    const disc = discrepancies.find(d => d.dimension === dim.key)
    if (disc) {
      const status = disc.severity === 'critical' ? 'critical' : 'warning'
      const score = status === 'critical' ? 0 : 60
      return { ...dim, score, status, detail: disc.detail || disc.description || '存在差异' }
    }
    return { ...dim, score: 100, status: 'ok', detail: '匹配正常' }
  })
})

async function viewDetail(batchNo: string) {
  try {
    detailData.value = await getMatchDetailApi(batchNo)
    detailVisible.value = true
  } catch (err: any) {
    ElMessage.error(err.message || '获取详情失败')
  }
}

async function downloadReport() {
  if (!detailData.value?.report_content) {
    ElMessage.warning('报告内容不存在')
    return
  }

  try {
    ElMessage.info('正在生成PDF，请稍候...')
    const filename = `三单匹配报告_${detailData.value.batch_no}.pdf`
    await exportMarkdownToPdf(detailData.value.report_content, filename)
    ElMessage.success('PDF下载成功')
  } catch (err: any) {
    ElMessage.error('PDF生成失败: ' + (err.message || '未知错误'))
  }
}

function renderReport(content: string): string {
  if (!content) return ''
  // 简单的 Markdown 渲染
  let html = content
    // 标题
    .replace(/^### (.+)$/gm, '<h4>$1</h4>')
    .replace(/^## (.+)$/gm, '<h3>$1</h3>')
    .replace(/^# (.+)$/gm, '<h2>$1</h2>')
    // 加粗
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    // 列表
    .replace(/^- (.+)$/gm, '<li>$1</li>')
    .replace(/^(\d+)\. (.+)$/gm, '<li>$2</li>')
    // 表格
    .replace(/\|(.+)\|/g, (match) => {
      if (match.includes('---')) return ''
      const cells = match.split('|').filter(Boolean).map(c => `<td>${c.trim()}</td>`).join('')
      return `<tr>${cells}</tr>`
    })
    // 图标
    .replace(/✅/g, '<span style="color:#10b981">✅</span>')
    .replace(/❌/g, '<span style="color:#ef4444">❌</span>')
    .replace(/⚠️/g, '<span style="color:#f59e0b">⚠️</span>')
    // 换行
    .replace(/\n/g, '<br/>')
  return html
}

// Helpers
function matchLevelLabel(level: string): string {
  const map: Record<string, string> = {
    '完全匹配': '完全匹配',
    '轻微差异': '轻微差异',
    '显著差异': '显著差异',
    '严重差异': '严重差异',
    matched: '完全匹配',
    partial: '部分匹配',
    mismatched: '不匹配',
  }
  return map[level] || level
}

function dimensionLabel(dim: string): string {
  const map: Record<string, string> = {
    price: '价格', quantity: '数量', items: '物料', dates: '日期',
    quantity_old: '数量', amount: '金额', item: '品项', date: '日期',
  }
  return map[dim] || dim
}

function scoreColor(score: number): string {
  if (score >= 95) return '#10b981'
  if (score >= 70) return '#f59e0b'
  return '#ef4444'
}

function formatDateTime(dt: string): string {
  if (!dt) return ''
  return new Date(dt).toLocaleString('zh-CN')
}

onMounted(async () => {
  // 从 AI 对话跳转过来，携带 session_id
  const querySessionId = route.query.session_id as string
  if (querySessionId) {
    sessionId.value = querySessionId
    chatStore.currentSessionId = querySessionId
    // 保存到 localStorage
    localStorage.setItem('match_session_id', querySessionId)
    // 清除 query 参数避免刷新重复执行
    router.replace({ path: '/match' })
  } else if (chatStore.currentSessionId) {
    // 从左侧会话列表选择的session
    sessionId.value = chatStore.currentSessionId
  } else {
    // 从 localStorage 恢复 session
    const savedSid = localStorage.getItem('match_session_id')
    if (savedSid) {
      sessionId.value = savedSid
      chatStore.currentSessionId = savedSid
    }
  }
  // 加载历史记录
  await fetchHistory()
  // 统计当前session的匹配次数
  if (sessionId.value) {
    matchCount.value = historyItems.value.filter(item => item.session_id === sessionId.value).length
  }
})

// 监听左侧会话列表的选择变化
watch(() => chatStore.currentSessionId, async (newSessionId) => {
  if (newSessionId && newSessionId !== sessionId.value) {
    sessionId.value = newSessionId
    await fetchHistory()
    matchCount.value = historyItems.value.filter(item => item.session_id === newSessionId).length
  } else if (!newSessionId) {
    // 切换到无session状态，加载所有历史
    sessionId.value = ''
    await fetchHistory()
    matchCount.value = 0
  }
})

// 页面激活时刷新历史记录（从其他页面切换回来时）
onActivated(() => {
  fetchHistory()
})
</script>

<style scoped lang="scss">
.match-view {
  padding: 24px;
  height: 100%;
  overflow-y: auto;
}

.page-header {
  margin-bottom: 20px;

  .header-content {
    h2 {
      font-size: 20px;
      font-weight: 700;
      color: #0F3B3E;
      margin: 0 0 6px;
    }

    p {
      font-size: 14px;
      color: #6b7280;
      margin: 0;
    }
  }
}

.match-tabs {
  :deep(.el-tabs__header) {
    margin-bottom: 20px;
  }
}

.upload-card {
  margin-bottom: 20px;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #0F3B3E;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.session-info {
  font-size: 12px;
  color: #6b7280;
  margin-left: 12px;
}

.upload-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin-bottom: 24px;
}

.upload-item {
  .upload-label {
    font-size: 14px;
    font-weight: 500;
    color: #374151;
    margin-bottom: 10px;
  }
}

.upload-box {
  width: 100%;

  :deep(.el-upload-dragger) {
    padding: 32px 16px;
    border-radius: 10px;
    border: 2px dashed #d1d5db;
    transition: border-color 0.2s;

    &:hover {
      border-color: #0F3B3E;
    }
  }
}

.upload-icon {
  font-size: 32px;
  color: #9ca3af;
  margin-bottom: 8px;
}

.upload-text {
  font-size: 13px;
  color: #6b7280;
}

.upload-actions {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.match-count-tip {
  font-size: 13px;
  color: #6b7280;
}

.result-card {
  .result-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  .result-actions {
    display: flex;
    gap: 8px;
  }
}

.report-dialog-content {
  .report-toolbar {
    display: flex;
    justify-content: flex-end;
    margin-bottom: 16px;
    padding-bottom: 16px;
    border-bottom: 1px solid #e5e7eb;
  }

  .report-body {
    max-height: 600px;
    overflow-y: auto;
    padding: 16px;
    background: #f9fafb;
    border-radius: 8px;
    line-height: 1.8;

    :deep(h2) {
      font-size: 18px;
      color: #0F3B3E;
      margin: 16px 0 12px;
    }

    :deep(h3) {
      font-size: 16px;
      color: #374151;
      margin: 14px 0 10px;
    }

    :deep(h4) {
      font-size: 14px;
      color: #4b5563;
      margin: 12px 0 8px;
    }

    :deep(table) {
      width: 100%;
      border-collapse: collapse;
      margin: 8px 0;

      td, th {
        border: 1px solid #e5e7eb;
        padding: 8px;
        font-size: 13px;
      }

      th {
        background: #f3f4f6;
        font-weight: 600;
      }
    }

    :deep(li) {
      margin: 4px 0;
      padding-left: 8px;
    }
  }
}

.score-section {
  display: flex;
  align-items: center;
  gap: 40px;
  padding: 20px 0;
}

.score-circle {
  flex-shrink: 0;
}

.score-value {
  font-size: 28px;
  font-weight: 700;
  color: #0F3B3E;
}

.score-details {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.detail-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.detail-label {
  font-size: 13px;
  color: #6b7280;
  min-width: 80px;
}

.detail-value {
  font-size: 14px;
  font-weight: 500;
  color: #0F3B3E;
}

.actions-section {
  padding: 16px;
  background: #fffbeb;
  border-radius: 8px;
  border: 1px solid #fde68a;

  h4 {
    margin: 0 0 8px;
    font-size: 14px;
    color: #92400e;
  }

  ul {
    margin: 0;
    padding-left: 20px;

    li {
      font-size: 13px;
      color: #92400e;
      margin-bottom: 4px;
    }
  }
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

.detail-content {
  h4 {
    margin: 20px 0 12px;
    font-size: 16px;
    font-weight: 600;
    color: #0F3B3E;
    border-bottom: 2px solid #0F3B3E;
    padding-bottom: 8px;
  }
}

.detail-header {
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 16px 0;
  border-bottom: 1px solid #e5e7eb;
  margin-bottom: 16px;
}

.detail-score {
  flex-shrink: 0;
}

.detail-info {
  flex: 1;

  h3 {
    margin: 0 0 8px;
    font-size: 18px;
  }

  p {
    margin: 4px 0;
    font-size: 14px;
    color: #6b7280;
  }
}

.detail-actions {
  flex-shrink: 0;
}

.discrepancy-item {
  margin-bottom: 12px;
}

.report-content {
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 16px;
  margin-top: 12px;
  font-size: 14px;
  line-height: 1.8;
  max-height: 400px;
  overflow-y: auto;

  :deep(h2) {
    font-size: 18px;
    color: #0F3B3E;
    margin: 16px 0 12px;
  }

  :deep(h3) {
    font-size: 16px;
    color: #374151;
    margin: 14px 0 10px;
  }

  :deep(h4) {
    font-size: 14px;
    color: #4b5563;
    margin: 12px 0 8px;
  }

  :deep(table) {
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0;

    td, th {
      border: 1px solid #e5e7eb;
      padding: 8px;
      font-size: 13px;
    }

    th {
      background: #f3f4f6;
      font-weight: 600;
    }
  }

  :deep(li) {
    margin: 4px 0;
    padding-left: 8px;
  }
}

.no-discrepancy {
  text-align: center;
  padding: 32px;
}
</style>
