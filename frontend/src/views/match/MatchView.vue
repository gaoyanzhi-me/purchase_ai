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
                  :on-change="(f: any) => handleFileChange('contract', f)"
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
                  :on-change="(f: any) => handleFileChange('po', f)"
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
                  class="upload-box"
                  drag
                  :auto-upload="false"
                  :limit="1"
                  :on-change="(f: any) => handleFileChange('invoice', f)"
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
                :disabled="!canMatch"
                @click="doMatch"
              >
                {{ matching ? 'AI 解析匹配中...' : '开始匹配' }}
              </el-button>
            </div>
          </el-card>

          <!-- 匹配结果 -->
          <el-card v-if="matchResult" shadow="never" class="result-card">
            <template #header>
              <div class="result-header">
                <span class="card-title">匹配结果</span>
                <el-tag
                  :type="matchResult.match_level === 'matched' ? 'success' : matchResult.match_level === 'partial' ? 'warning' : 'danger'"
                  size="large"
                >
                  {{ matchLevelLabel(matchResult.match_level) }}
                </el-tag>
              </div>
            </template>
            <div class="result-body">
              <div class="score-section">
                <div class="score-circle">
                  <el-progress
                    type="dashboard"
                    :percentage="matchResult.overall_score"
                    :color="scoreColor(matchResult.overall_score)"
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
                    <span class="detail-label">差异数量</span>
                    <span class="detail-value">{{ matchResult.discrepancy_count }}</span>
                  </div>
                  <div class="detail-item">
                    <span class="detail-label">严重程度</span>
                    <el-tag :type="matchResult.severity === 'critical' ? 'danger' : matchResult.severity === 'warning' ? 'warning' : 'info'" size="small">
                      {{ matchResult.severity }}
                    </el-tag>
                  </div>
                </div>
              </div>
              <div v-if="matchResult.suggested_actions.length > 0" class="actions-section">
                <h4>建议操作</h4>
                <ul>
                  <li v-for="(action, idx) in matchResult.suggested_actions" :key="idx">{{ action }}</li>
                </ul>
              </div>
            </div>
          </el-card>
        </div>
      </el-tab-pane>

      <!-- 历史记录 -->
      <el-tab-pane label="历史记录" name="history">
        <el-card shadow="never">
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
                  :type="row.match_level === 'matched' ? 'success' : row.match_level === 'partial' ? 'warning' : 'danger'"
                  size="small"
                >
                  {{ matchLevelLabel(row.match_level) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="匹配得分" width="120">
              <template #default="{ row }">
                <span :style="{ color: scoreColor(row.overall_score), fontWeight: 600 }">
                  {{ row.overall_score }}%
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="170">
              <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="140" fixed="right">
              <template #default="{ row }">
                <el-button text type="primary" size="small" @click="viewDetail(row.batch_no)">详情</el-button>
                <el-button
                  v-if="row.report_url"
                  text
                  type="success"
                  size="small"
                  @click="downloadReport(row.report_url)"
                >
                  报告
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
      title="匹配详情"
      width="800px"
      destroy-on-close
    >
      <div v-if="detailData" class="detail-content">
        <div class="detail-score">
          <span>综合匹配得分：</span>
          <strong :style="{ color: scoreColor(detailData.overall_score) }">
            {{ detailData.overall_score }}%
          </strong>
          <el-tag
            :type="detailData.match_level === 'matched' ? 'success' : detailData.match_level === 'partial' ? 'warning' : 'danger'"
            style="margin-left: 12px;"
          >
            {{ matchLevelLabel(detailData.match_level) }}
          </el-tag>
        </div>
        <h4>差异明细</h4>
        <el-table :data="detailData.discrepancies" border stripe v-if="detailData.discrepancies.length > 0">
          <el-table-column prop="dimension" label="维度" width="100">
            <template #default="{ row }">
              <el-tag size="small" :type="row.severity === 'critical' ? 'danger' : 'warning'">
                {{ dimensionLabel(row.dimension) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="severity" label="严重程度" width="100">
            <template #default="{ row }">
              <el-tag size="small" :type="row.severity === 'critical' ? 'danger' : 'warning'">
                {{ row.severity }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="description" label="描述" min-width="200" />
          <el-table-column prop="detail" label="详细" min-width="200" />
        </el-table>
        <div v-else class="no-discrepancy">无差异项</div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import {
  getMatchHistoryApi,
  getMatchDetailApi,
  uploadMatchFilesApi,
  type MatchBatchItem,
  type MatchUploadResult,
  type MatchDetailResponse,
} from '@/api/match'

const activeTab = ref('upload')
const matching = ref(false)

// Upload
const files = reactive<{ contract: File | null; po: File | null; invoice: File | null }>({
  contract: null, po: null, invoice: null,
})

const matchResult = ref<MatchUploadResult | null>(null)

const canMatch = computed(() => files.contract && files.po && files.invoice)

function handleFileChange(type: 'contract' | 'po' | 'invoice', file: any) {
  files[type] = file.raw
}

async function doMatch() {
  if (!files.contract || !files.po || !files.invoice) return
  matching.value = true
  matchResult.value = null
  try {
    const result = await uploadMatchFilesApi(files.contract, files.po, files.invoice)
    matchResult.value = result
    ElMessage.success('匹配完成')
  } catch (err: any) {
    ElMessage.error(err.message || '匹配失败')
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
    const res = await getMatchHistoryApi(historyPage.value, historyPageSize)
    historyItems.value = res.items
    historyTotal.value = res.total
  } catch (err: any) {
    ElMessage.error(err.message || '获取历史记录失败')
  } finally {
    historyLoading.value = false
  }
}

// Detail
const detailVisible = ref(false)
const detailData = ref<MatchDetailResponse | null>(null)

async function viewDetail(batchNo: string) {
  try {
    detailData.value = await getMatchDetailApi(batchNo)
    detailVisible.value = true
  } catch (err: any) {
    ElMessage.error(err.message || '获取详情失败')
  }
}

function downloadReport(url: string) {
  window.open(url, '_blank')
}

// Helpers
function matchLevelLabel(level: string): string {
  const map: Record<string, string> = { matched: '完全匹配', partial: '部分匹配', mismatched: '不匹配' }
  return map[level] || level
}

function dimensionLabel(dim: string): string {
  const map: Record<string, string> = { quantity: '数量', amount: '金额', item: '品项', date: '日期' }
  return map[dim] || dim
}

function scoreColor(score: number): string {
  if (score >= 90) return '#F97316'
  if (score >= 70) return '#EA580C'
  return '#ef4444'
}

function formatDateTime(dt: string): string {
  if (!dt) return ''
  return new Date(dt).toLocaleString('zh-CN')
}

onMounted(() => {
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
  justify-content: center;
}

.result-card {
  .result-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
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
    margin: 16px 0 10px;
    font-size: 15px;
    color: #0F3B3E;
  }
}

.detail-score {
  display: flex;
  align-items: center;
  padding: 12px 0;
  font-size: 16px;
  color: #374151;
  border-bottom: 1px solid #e5e7eb;

  strong {
    font-size: 24px;
  }
}

.no-discrepancy {
  text-align: center;
  padding: 32px;
  color: #9ca3af;
  font-size: 14px;
}
</style>
