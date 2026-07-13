<template>
  <div class="requirement-view">

    <!-- ===== 最终报告模式：占据整个右侧面板 ===== -->
    <template v-if="isFinal">
      <div class="final-report">
        <div class="final-report-header">
          <div class="final-report-title">
            <span class="report-icon">📋</span>
            <span>采购需求报告</span>
          </div>
          <div class="final-report-actions">
            <el-tag type="success" size="large">✅ 已确认提交</el-tag>
            <el-tag :type="confidenceTagType" size="large">置信度 {{ confidence }}%</el-tag>
            <el-button @click="downloadReport" size="large">
              📥 下载报告
            </el-button>
            <el-button type="primary" @click="newAnalysis" size="large">
              ➕ 新建分析
            </el-button>
          </div>
        </div>

        <div class="final-report-body">
          <!-- 基本信息 -->
          <div class="report-section">
            <h3 class="section-title">基本信息</h3>
            <div class="report-grid">
              <div class="report-field">
                <span class="field-label">需求类别</span>
                <span class="field-value">{{ analysis?.category }}</span>
              </div>
              <div class="report-field">
                <span class="field-label">需求描述</span>
                <span class="field-value">{{ queryText }}</span>
              </div>
              <div class="report-field">
                <span class="field-label">需求完整度</span>
                <span class="field-value">
                  <el-progress
                    :percentage="analysis?.completeness_score || 0"
                    :color="scoreColor(analysis?.completeness_score || 0)"
                    :stroke-width="10"
                    style="width: 200px;"
                  />
                </span>
              </div>
              <div class="report-field">
                <span class="field-label">分析摘要</span>
                <span class="field-value">{{ analysis?.summary }}</span>
              </div>
            </div>
          </div>

          <!-- 已识别信息 -->
          <div v-if="analysis?.identified_fields?.length" class="report-section">
            <h3 class="section-title">✅ 已识别的信息</h3>
            <div class="field-tags">
              <el-tag v-for="f in analysis.identified_fields" :key="f" type="success" effect="plain">{{ f }}</el-tag>
            </div>
          </div>

          <!-- 库存状态 -->
          <div v-if="analysis?.stock?.length" class="report-section">
            <h3 class="section-title">📦 库存状态</h3>
            <div class="report-grid">
              <div v-for="item in analysis.stock" :key="item.item_name" class="report-stock-card">
                <div class="stock-header">
                  <span class="stock-name">{{ item.item_name }}</span>
                  <el-tag
                    :type="item.status === 'critical' ? 'danger' : item.status === 'low' ? 'warning' : 'success'"
                    size="small" effect="plain"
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

          <!-- 预算状态 -->
          <div v-if="(analysis?.budget?.budget_total ?? 0) > 0" class="report-section">
            <h3 class="section-title">💰 预算状态</h3>
            <div class="report-budget-card">
              <div class="budget-top">
                <span>{{ analysis?.budget?.department }}</span>
                <el-tag
                  :type="analysis?.budget?.status === 'available' ? 'success' : analysis?.budget?.status === 'insufficient' ? 'warning' : 'danger'"
                  size="small"
                >
                  {{ budgetStatusLabel(analysis?.budget?.status ?? '') }}
                </el-tag>
              </div>
              <el-progress
                :percentage="Math.min(analysis?.budget?.usage_rate ?? 0, 100)"
                :color="(analysis?.budget?.usage_rate ?? 0) > 90 ? '#ef4444' : (analysis?.budget?.usage_rate ?? 0) > 70 ? '#f59e0b' : '#10b981'"
                :stroke-width="12"
              />
              <div class="budget-numbers">
                <span>已用 ¥{{ formatMoney(analysis?.budget?.budget_used ?? 0) }}</span>
                <span>剩余 ¥{{ formatMoney(analysis?.budget?.budget_available ?? 0) }}</span>
              </div>
            </div>
          </div>

          <!-- 补充信息明细 -->
          <div v-if="allFieldsWithAnswers.length > 0" class="report-section">
            <h3 class="section-title">📝 补充信息明细</h3>
            <div class="report-detail-table">
              <div v-for="item in allFieldsWithAnswers" :key="item.field" class="detail-row">
                <span class="detail-label">
                  <el-tag v-if="item.level === 'required'" type="danger" size="small" effect="plain">必须</el-tag>
                  <el-tag v-else-if="item.level === 'recommended'" type="warning" size="small" effect="plain">建议</el-tag>
                  <el-tag v-else size="small" effect="plain">可选</el-tag>
                  {{ getFieldLabel(item.field) }}
                </span>
                <span :class="['detail-value', !item.answer ? 'skipped' : '']">
                  {{ item.answer || '未提供' }}
                </span>
              </div>
            </div>
          </div>

          <!-- 异常提醒 -->
          <div v-if="analysis?.anomalies?.length" class="report-section">
            <h3 class="section-title">🔍 异常提醒</h3>
            <div v-for="(a, idx) in analysis.anomalies" :key="idx" :class="['anomaly-card', a.severity]">
              <el-tag :type="a.severity === 'error' ? 'danger' : 'warning'" size="small">
                {{ a.severity === 'error' ? '错误' : '警告' }}
              </el-tag>
              <div class="anomaly-body">
                <p class="anomaly-type">{{ getAnomalyTypeLabel(a.type) }}</p>
                <p class="anomaly-desc">{{ a.description }}</p>
                <p class="anomaly-suggest">建议：{{ a.suggestion }}</p>
              </div>
            </div>
          </div>

          <!-- 置信度提示 -->
          <div class="report-tip">
            <el-icon><InfoFilled /></el-icon>
            <span v-if="confidence >= 80">信息较完整，已提交询价流程。</span>
            <span v-else-if="confidence >= 50">部分信息缺失，审批环节可能要求补充。</span>
            <span v-else>关键信息不足，建议补充后重新提交。</span>
          </div>
        </div>
      </div>
    </template>

    <!-- ===== 分析流程模式 ===== -->
    <template v-else>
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
      <div v-if="(analysis?.budget?.budget_total ?? 0) > 0" class="inline-data-section">
        <h4>💰 预算状态</h4>
        <div class="inline-budget">
          <div class="budget-header">
            <span>{{ analysis?.budget?.department }}</span>
            <el-tag
              :type="analysis?.budget?.status === 'available' ? 'success' : analysis?.budget?.status === 'insufficient' ? 'warning' : 'danger'"
              size="small"
            >
              {{ budgetStatusLabel(analysis?.budget?.status ?? '') }}
            </el-tag>
          </div>
          <el-progress
            :percentage="Math.min(analysis?.budget?.usage_rate ?? 0, 100)"
            :color="(analysis?.budget?.usage_rate ?? 0) > 90 ? '#ef4444' : (analysis?.budget?.usage_rate ?? 0) > 70 ? '#f59e0b' : '#10b981'"
            :stroke-width="12"
          />
          <div class="budget-numbers">
            <span>已用 ¥{{ formatMoney(analysis?.budget?.budget_used ?? 0) }}</span>
            <span>剩余 ¥{{ formatMoney(analysis?.budget?.budget_available ?? 0) }}</span>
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
              <span class="missing-field-name">{{ getFieldLabel(item.field) }}</span>
              <span>{{ item.question }}</span>
            </div>
            <div class="missing-action">
              <el-input
                v-model="item.answer"
                :placeholder="'请填写' + getFieldLabel(item.field)"
                size="small"
                :disabled="isLocked"
              />
              <el-button
                v-if="!isLocked"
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
              <span class="missing-field-name">{{ getFieldLabel(item.field) }}</span>
              <span>{{ item.question }}</span>
            </div>
            <div class="missing-action">
              <el-input
                v-model="item.answer"
                :placeholder="'请填写' + getFieldLabel(item.field)"
                size="small"
                :disabled="isLocked"
              />
              <el-button
                v-if="!isLocked"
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
              <span class="missing-field-name">{{ getFieldLabel(item.field) }}</span>
              <span>{{ item.question }}</span>
            </div>
            <div class="missing-action">
              <el-input
                v-model="item.answer"
                :placeholder="'可选填写'"
                size="small"
                :disabled="isLocked"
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
            <p class="anomaly-type">{{ getAnomalyTypeLabel(item.type) }}</p>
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
    </template><!-- /v-else 分析流程模式 -->

    <!-- 提交确认弹窗：完整报告预览 -->
    <el-dialog
      v-model="showSubmitDialog"
      title="📋 采购需求报告确认"
      width="780px"
      :close-on-click-modal="false"
      destroy-on-close
      top="4vh"
    >
      <div class="dialog-report">
        <!-- 基本信息 -->
        <div class="dialog-section">
          <div class="dialog-section-title">基本信息</div>
          <div class="dialog-info-grid">
            <div class="dialog-info-item">
              <span class="dialog-label">需求类别</span>
              <span class="dialog-value">{{ analysis?.category }}</span>
            </div>
            <div class="dialog-info-item">
              <span class="dialog-label">需求描述</span>
              <span class="dialog-value">{{ queryText }}</span>
            </div>
            <div class="dialog-info-item">
              <span class="dialog-label">需求完整度</span>
              <span class="dialog-value">
                <el-progress
                  :percentage="analysis?.completeness_score || 0"
                  :color="scoreColor(analysis?.completeness_score || 0)"
                  :stroke-width="10"
                  style="width: 180px;"
                />
              </span>
            </div>
            <div class="dialog-info-item">
              <span class="dialog-label">分析摘要</span>
              <span class="dialog-value">{{ analysis?.summary }}</span>
            </div>
          </div>
        </div>

        <!-- 库存状态 -->
        <div v-if="analysis?.stock?.length" class="dialog-section">
          <div class="dialog-section-title">📦 库存状态</div>
          <div class="dialog-stock-grid">
            <div v-for="item in analysis.stock" :key="item.item_name" class="dialog-stock-item">
              <div class="stock-top">
                <span class="stock-name">{{ item.item_name }}</span>
                <el-tag
                  :type="item.status === 'critical' ? 'danger' : item.status === 'low' ? 'warning' : 'success'"
                  size="small" effect="plain"
                >{{ item.status === 'critical' ? '紧缺' : item.status === 'low' ? '偏低' : '充足' }}</el-tag>
              </div>
              <el-progress
                :percentage="Math.min(item.safety_stock > 0 ? (item.current_stock / item.safety_stock) * 100 : 100, 100)"
                :color="item.status === 'critical' ? '#ef4444' : item.status === 'low' ? '#f59e0b' : '#10b981'"
                :stroke-width="6"
              />
              <div class="stock-bottom">
                <span>库存 {{ item.current_stock }}</span>
                <span>安全库存 {{ item.safety_stock }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 预算状态 -->
        <div v-if="(analysis?.budget?.budget_total ?? 0) > 0" class="dialog-section">
          <div class="dialog-section-title">💰 预算状态</div>
          <div class="dialog-budget">
            <div class="budget-top-row">
              <span>{{ analysis?.budget?.department }}</span>
              <el-tag
                :type="analysis?.budget?.status === 'available' ? 'success' : analysis?.budget?.status === 'insufficient' ? 'warning' : 'danger'"
                size="small"
              >{{ budgetStatusLabel(analysis?.budget?.status ?? '') }}</el-tag>
            </div>
            <el-progress
              :percentage="Math.min(analysis?.budget?.usage_rate ?? 0, 100)"
              :color="(analysis?.budget?.usage_rate ?? 0) > 90 ? '#ef4444' : (analysis?.budget?.usage_rate ?? 0) > 70 ? '#f59e0b' : '#10b981'"
              :stroke-width="10"
            />
            <div class="budget-num-row">
              <span>已用 ¥{{ formatMoney(analysis?.budget?.budget_used ?? 0) }}</span>
              <span>剩余 ¥{{ formatMoney(analysis?.budget?.budget_available ?? 0) }}</span>
            </div>
          </div>
        </div>

        <!-- 补充信息 -->
        <div v-if="allFieldsWithAnswers.length > 0" class="dialog-section">
          <div class="dialog-section-title">📝 补充信息</div>
          <div class="dialog-fields-table">
            <div v-for="item in allFieldsWithAnswers" :key="item.field" class="dialog-field-row">
              <span class="dialog-field-label">
                <el-tag v-if="item.level === 'required'" type="danger" size="small" effect="plain">必须</el-tag>
                <el-tag v-else-if="item.level === 'recommended'" type="warning" size="small" effect="plain">建议</el-tag>
                <el-tag v-else size="small" effect="plain">可选</el-tag>
                {{ getFieldLabel(item.field) }}
              </span>
              <span :class="['dialog-field-value', !item.answer ? 'skipped' : '']">
                {{ item.answer || '未提供' }}
              </span>
            </div>
          </div>
        </div>

        <!-- 异常提醒 -->
        <div v-if="analysis?.anomalies?.length" class="dialog-section">
          <div class="dialog-section-title">🔍 异常提醒</div>
          <div v-for="(a, idx) in analysis.anomalies" :key="idx" :class="['dialog-anomaly', a.severity]">
            <el-tag :type="a.severity === 'error' ? 'danger' : 'warning'" size="small">
              {{ a.severity === 'error' ? '错误' : '警告' }}
            </el-tag>
            <div class="anomaly-body">
              <p class="anomaly-type">{{ getAnomalyTypeLabel(a.type) }}</p>
              <p class="anomaly-desc">{{ a.description }}</p>
              <p class="anomaly-suggest">建议：{{ a.suggestion }}</p>
            </div>
          </div>
        </div>

        <!-- 置信度提示 -->
        <div class="dialog-tip">
          <el-icon><InfoFilled /></el-icon>
          <span v-if="confidence >= 80">信息较完整，可以提交询价。</span>
          <span v-else-if="confidence >= 50">部分信息缺失，提交后审批环节可能要求补充。</span>
          <span v-else>关键信息不足，建议补充后再提交。</span>
        </div>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-tag :type="confidenceTagType" size="large" style="margin-right: auto;">
            置信度 {{ confidence }}%
          </el-tag>
          <el-button size="large" @click="showSubmitDialog = false">取消</el-button>
          <el-button type="primary" size="large" :loading="submitting" @click="confirmSubmit">
            确认提交
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { InfoFilled, ArrowDown } from '@element-plus/icons-vue'
import { useSSE } from '@/composables/useSSE'
import { useAuthStore } from '@/stores/auth'
import { useRequirementStore } from '@/stores/requirement'

const route = useRoute()
const router = useRouter()
import {
  saveRequirementStateApi,
  getRequirementStateApi,
  lockRequirementApi,
  type RequirementState,
} from '@/api/requirement'
import { createSessionApi } from '@/api/session'
import { saveMessageApi, updateMessageApi, getMessagesApi } from '@/api/message'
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
const showSubmitDialog = ref(false)
const submitting = ref(false)
const assistantMessageId = ref<string | null>(null)

// 各区块折叠状态
const collapsed = ref({
  input: false,
  markdown: true,
  analysis: false,
  result: false,
})

// === Deep Thinking 面板状态 ===
interface ThinkingStep {
  node: string
  label: string
  status: 'running' | 'done'
}

const thinkingSteps = ref<ThinkingStep[]>([])
const thinkingCollapsed = ref(false)

const nodeLabelMap: Record<string, string> = {
  context_prepare: '正在查询业务数据（采购历史、库存、预算）',
  reasoning: 'AI 正在深度分析需求',
  result_format: '正在生成分析报告',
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
  analysis.value = (raw.data || raw) as StructuredAnalysisResult
  stage.value = 'analyzed'
  showMarkdown.value = false

  // 分析结果到达后，延迟折叠思考面板
  setTimeout(() => {
    thinkingCollapsed.value = true
  }, 800)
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
    const res = await getRequirementStateApi(sid) as unknown as RequirementState
    console.log('[loadState] requirement_state for', sid, ':', res)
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
      return // 成功加载，直接返回
    }
  } catch (e) {
    console.error('加载需求分析状态失败:', e)
  }

  // requirement_state 为空或加载失败，尝试从 ChatMessage 恢复
  await loadStateFromMessages(sid)
}

async function loadStateFromMessages(sid: string) {
  try {
    const res = await getMessagesApi(sid, 1, 200)
    console.log('[loadStateFromMessages] messages for', sid, ':', res)
    if (!res || !res.items || res.items.length === 0) {
      console.warn('[loadStateFromMessages] 无消息数据, sid:', sid)
      // 无消息也无状态，至少设置 sessionId 让页面不为空
      sessionId.value = sid
      stage.value = 'idle'
      return
    }

    sessionId.value = sid

    // 找用户消息作为需求描述
    const userMsg = res.items.find(m => m.role === 'user')
    if (userMsg) {
      queryText.value = userMsg.content
    }

    // 找 AI 回复中的结构化结果
    const assistantMsgs = res.items.filter(m => m.role === 'assistant')
    for (const msg of assistantMsgs) {
      if (msg.result_data) {
        const rd = msg.result_data as Record<string, unknown>
        // 最终报告
        if (rd.type === 'requirement_report') {
          assistantMessageId.value = msg.id
          analysis.value = rd.analysis as StructuredAnalysisResult
          isLocked.value = true
          stage.value = 'submitted'
          markdownContent.value = msg.content || ''
          showMarkdown.value = false
          // 恢复 filled_fields
          if (rd.filled_fields && analysis.value?.missing_fields) {
            const filled = rd.filled_fields as Array<{ field: string; answer: string }>
            for (const f of analysis.value.missing_fields) {
              const match = filled.find(ff => ff.field === f.field)
              if (match?.answer) f.answer = match.answer
            }
          }
          return
        }
        // 普通分析结果（非最终报告）
        if (rd.completeness_score !== undefined || rd.category) {
          assistantMessageId.value = msg.id
          analysis.value = rd as unknown as StructuredAnalysisResult
          stage.value = 'analyzed'
          markdownContent.value = msg.content || ''
          showMarkdown.value = false
          return
        }
      }
    }

    // 没有结构化数据，只恢复 markdown 内容
    if (assistantMsgs.length > 0) {
      markdownContent.value = assistantMsgs[assistantMsgs.length - 1].content || ''
      showMarkdown.value = true
      stage.value = 'idle'
    }
  } catch (e) {
    console.error('[loadStateFromMessages] 失败:', e)
    // 加载失败也设置 sessionId，避免重复尝试
    sessionId.value = sid
    stage.value = 'idle'
  }
}

function newAnalysis() {
  sessionId.value = ''  // 清空 session_id，在 doAnalyze 中会调用 createSessionApi 创建新会话
  stage.value = 'idle'
  analysis.value = null
  markdownContent.value = ''
  showMarkdown.value = false
  queryText.value = ''
  isLocked.value = false
  assistantMessageId.value = null
  thinkingSteps.value = []
  thinkingCollapsed.value = false
  reqStore.setCurrentSessionId('')
  localStorage.removeItem('requirement_session_id')
  // 重置折叠状态
  collapsed.value = { input: false, markdown: true, analysis: false, result: false }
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
      localStorage.setItem('requirement_session_id', querySessionId)
      reqStore.setCurrentSessionId(querySessionId)
    }
    // 清除 query 参数避免刷新重复执行
    router.replace({ path: '/requirement' })
    // 延迟执行，确保页面渲染完成
    setTimeout(() => doAnalyze(skipSaveUserMsg), 100)
    return
  }

  // 从 localStorage 恢复 session
  const savedSid = localStorage.getItem('requirement_session_id')
  if (savedSid) {
    await loadState(savedSid)
    reqStore.setCurrentSessionId(savedSid)
  }
  // 注意：不在这里生成 session_id，而是在 doAnalyze 中调用 createSessionApi 创建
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
// 同时覆盖下划线形式和空格形式，以及单复数变体
const fieldLabelMap: Record<string, string> = {
  // 需求相关
  item_detail: '物品详情',
  item_name: '物品名称',
  item: '物品',
  quantity: '采购数量',
  budget: '预算金额',
  budget_amount: '预算金额',
  specification: '规格型号',
  specifications: '规格型号',
  brand: '品牌要求',
  model: '型号要求',
  supplier: '供应商偏好',
  // 质量与验收
  quality: '质量要求',
  quality_standard: '质量标准',
  quality_standards: '质量标准',
  acceptance_criteria: '验收标准',
  inspection: '检验要求',
  // 交付与物流
  delivery_date: '交付时间',
  delivery_time: '交付时间',
  delivery_location: '交付地点',
  transport: '运输要求',
  packaging: '包装要求',
  // 售后与保修
  warranty: '保修期限',
  warranty_period: '保修期限',
  after_sales: '售后服务',
  installation: '安装服务',
  // 商务条款
  unit_price: '单价',
  payment_method: '付款方式',
  contract: '合同要求',
  // 材料与规格
  material: '材质要求',
  color: '颜色要求',
  size: '尺寸要求',
  weight: '重量要求',
  technical_requirement: '技术要求',
  // 其他
  priority: '优先级',
  purpose: '用途说明',
  department: '使用部门',
  project: '所属项目',
  remark: '备注',
  // 带空格的常见英文字段名（LLM 可能输出）
  'quality standards': '质量标准',
  'supplier preference': '供应商偏好',
  'supplier preferences': '供应商偏好',
  'delivery date': '交付时间',
  'warranty period': '保修期限',
  'payment terms': '付款方式',
  'acceptance criteria': '验收标准',
  'technical requirement': '技术要求',
  'technical requirements': '技术要求',
}

function getFieldLabel(field: string): string {
  if (!field) return ''
  // 直接匹配
  if (fieldLabelMap[field]) return fieldLabelMap[field]
  // 统一转小写后匹配
  const lower = field.toLowerCase().trim()
  if (fieldLabelMap[lower]) return fieldLabelMap[lower]
  // 去掉下划线/空格后匹配
  const normalized = lower.replace(/[\s_]+/g, '_')
  if (fieldLabelMap[normalized]) return fieldLabelMap[normalized]
  // 兜底：去掉下划线转中文展示，避免显示英文
  return field.replace(/[_]/g, ' ')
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

async function doAnalyze(skipSaveUserMsg = false) {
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
  thinkingSteps.value = []
  thinkingCollapsed.value = false

  // 如果没有会话 ID（非跳转场景），创建新会话
  if (!sessionId.value) {
    try {
      const sessionRes = await createSessionApi({
        title: text.substring(0, 50),
        category: 'requirement',
      })
      sessionId.value = sessionRes.session_id
      // 保存 session ID 到 localStorage（仅在创建成功后）
      localStorage.setItem('requirement_session_id', sessionId.value)
      reqStore.setCurrentSessionId(sessionId.value)
    } catch (e) {
      console.error('创建会话失败:', e)
      ElMessage.error('创建会话失败')
      stage.value = 'idle'
      return
    }
  }

  // 保存用户消息到 ChatMessage 表（仅在非跳转场景，避免重复保存）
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
      { message: text, session_id: sessionId.value, intent: 'requirement' },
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
      // 等待至少1秒，确保用户消息先保存完成（按时间顺序）
      await new Promise(resolve => setTimeout(resolve, 1000))

      // 分析完成，保存 AI 回复到 ChatMessage 表
      try {
        const savedMsg = await saveMessageApi({
          session_id: sessionId.value,
          role: 'assistant',
          content: content.value,
          result_data: analysis.value as unknown as Record<string, unknown>,
        })
        assistantMessageId.value = savedMsg?.id || null
      } catch (e) {
        console.error('保存AI消息失败:', e)
      }
      // 保存状态并刷新历史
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

  // 打开确认弹窗，展示完整报告
  showSubmitDialog.value = true
}

async function confirmSubmit() {
  submitting.value = true
  try {
    await handleFinalSubmit()
    showSubmitDialog.value = false
  } finally {
    submitting.value = false
  }
}

async function handleFinalSubmit() {
  // 设置为 submitted 阶段 + 锁定状态
  stage.value = 'submitted'
  isLocked.value = true

  // 先锁定后保存，确保 requirement_state.locked = true
  try {
    await lockRequirementApi(sessionId.value)
  } catch (e) {
    console.error('锁定会话失败:', e)
  }
  await saveState()

  // 更新 AI 消息为最终报告（而非新建）
  try {
    const finalReport = {
      type: 'requirement_report',
      query_text: queryText.value,
      analysis: analysis.value,
      filled_fields: allFieldsWithAnswers.value.map(f => ({
        field: f.field,
        label: getFieldLabel(f.field),
        answer: f.answer,
        level: f.level,
      })),
      confidence: confidence.value,
      submitted_at: new Date().toISOString(),
    }
    // 生成完整的报告文本内容
    const lines: string[] = []
    lines.push('📋 采购需求报告')
    lines.push('')
    lines.push('【基本信息】')
    lines.push(`需求类别: ${analysis.value?.category}`)
    lines.push(`需求描述: ${queryText.value}`)
    lines.push(`需求完整度: ${analysis.value?.completeness_score}%`)
    lines.push(`置信度: ${confidence.value}%`)
    lines.push(`分析摘要: ${analysis.value?.summary}`)

    if (analysis.value?.identified_fields?.length) {
      lines.push('')
      lines.push('【已识别的信息】')
      analysis.value.identified_fields.forEach(f => lines.push(`- ${f}`))
    }

    if (analysis.value?.stock?.length) {
      lines.push('')
      lines.push('【库存状态】')
      analysis.value.stock.forEach(item => {
        const statusText = item.status === 'critical' ? '紧缺' : item.status === 'low' ? '偏低' : '充足'
        lines.push(`- ${item.item_name}: 库存 ${item.current_stock}, 安全库存 ${item.safety_stock} [${statusText}]`)
      })
    }

    if ((analysis.value?.budget?.budget_total ?? 0) > 0) {
      lines.push('')
      lines.push('【预算状态】')
      lines.push(`部门: ${analysis.value?.budget?.department}`)
      lines.push(`总预算: ¥${formatMoney(analysis.value?.budget?.budget_total ?? 0)}`)
      lines.push(`已用: ¥${formatMoney(analysis.value?.budget?.budget_used ?? 0)}`)
      lines.push(`剩余: ¥${formatMoney(analysis.value?.budget?.budget_available ?? 0)}`)
      lines.push(`状态: ${budgetStatusLabel(analysis.value?.budget?.status ?? '')}`)
    }

    if (allFieldsWithAnswers.value.length > 0) {
      lines.push('')
      lines.push('【补充信息明细】')
      allFieldsWithAnswers.value.forEach(item => {
        const levelTag = item.level === 'required' ? '[必须]' : item.level === 'recommended' ? '[建议]' : '[可选]'
        const value = item.answer || '未提供'
        lines.push(`${levelTag} ${getFieldLabel(item.field)}: ${value}`)
      })
    }

    if (analysis.value?.anomalies?.length) {
      lines.push('')
      lines.push('【异常提醒】')
      analysis.value.anomalies.forEach(a => {
        const sev = a.severity === 'error' ? '错误' : '警告'
        const typeName = getAnomalyTypeLabel(a.type)
        lines.push(`[${sev}] ${typeName}: ${a.description}`)
        lines.push(`  建议: ${a.suggestion}`)
      })
    }

    const reportContent = lines.join('\n')
    const reportData = { session_id: sessionId.value, content: reportContent, result_data: finalReport }

    if (assistantMessageId.value) {
      // 更新已有消息
      await updateMessageApi(assistantMessageId.value, reportData)
    } else {
      // 兜底：如果没有 ID 则新建
      const saved = await saveMessageApi({ ...reportData, role: 'assistant' })
      assistantMessageId.value = saved?.id || null
    }
  } catch (e) {
    console.error('保存最终报告失败:', e)
  }

  await reqStore.loadHistory()
  ElMessage.success('需求单已确认提交，此轮对话完成')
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

function getAnomalyTypeLabel(type: string): string {
  if (!type) return '未知异常'
  const map: Record<string, string> = {
    cycle_too_short: '交付周期过短',
    budget_approval_issue: '预算审批问题',
    budget_insufficient: '预算不足',
    budget_exceeded: '预算超支',
    stock_critical: '库存紧缺',
    stock_low: '库存偏低',
    supplier_risk: '供应商风险',
    quality_risk: '质量风险',
    delivery_risk: '交付风险',
    specification_ambiguous: '规格模糊',
    quantity_unreasonable: '数量异常',
    price_anomaly: '价格异常',
    missing_info: '信息缺失',
    inconsistent_data: '数据不一致',
    compliance_risk: '合规风险',
    deadline_risk: '工期风险',
    cost_overrun: '成本超支',
    duplicate_request: '重复需求',
  }
  // 已知映射直接返回
  if (map[type]) return map[type]
  // 兜底：下划线替换为空格，首字母大写（英文 → 可读格式）
  return type.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

function formatMoney(n: number): string {
  return n.toLocaleString('zh-CN')
}

function downloadReport() {
  if (!analysis.value) return

  const filledRows = allFieldsWithAnswers.value.map(item => {
    const label = getFieldLabel(item.field)
    const levelTag = item.level === 'required' ? '[必须]' : item.level === 'recommended' ? '[建议]' : '[可选]'
    const value = item.answer || '未提供'
    return `<tr><td style="padding:8px 12px;border-bottom:1px solid #eee;color:#6b7280;width:180px;">${levelTag} ${label}</td><td style="padding:8px 12px;border-bottom:1px solid #eee;">${value}</td></tr>`
  }).join('')

  const stockRows = (analysis.value.stock || []).map(item => {
    const statusText = item.status === 'critical' ? '紧缺' : item.status === 'low' ? '偏低' : '充足'
    return `<tr><td style="padding:6px 12px;border-bottom:1px solid #eee;">${item.item_name}</td><td style="padding:6px 12px;border-bottom:1px solid #eee;">${item.current_stock}</td><td style="padding:6px 12px;border-bottom:1px solid #eee;">${item.safety_stock}</td><td style="padding:6px 12px;border-bottom:1px solid #eee;">${statusText}</td></tr>`
  }).join('')

  const anomalyRows = (analysis.value.anomalies || []).map(a => {
    const sev = a.severity === 'error' ? '错误' : '警告'
    return `<tr><td style="padding:6px 12px;border-bottom:1px solid #eee;">${sev}</td><td style="padding:6px 12px;border-bottom:1px solid #eee;">${getAnomalyTypeLabel(a.type)}</td><td style="padding:6px 12px;border-bottom:1px solid #eee;">${a.description}</td><td style="padding:6px 12px;border-bottom:1px solid #eee;">${a.suggestion}</td></tr>`
  }).join('')

  const budget = analysis.value.budget
  const budgetHtml = (budget?.budget_total ?? 0) > 0 ? `
    <h3 style="margin:24px 0 12px;color:#0F3B3E;font-size:16px;">💰 预算状态</h3>
    <table style="width:100%;border-collapse:collapse;font-size:13px;">
      <tr><td style="padding:6px 12px;color:#6b7280;">部门</td><td style="padding:6px 12px;">${budget!.department}</td></tr>
      <tr><td style="padding:6px 12px;color:#6b7280;">总预算</td><td style="padding:6px 12px;">¥${formatMoney(budget!.budget_total)}</td></tr>
      <tr><td style="padding:6px 12px;color:#6b7280;">已用</td><td style="padding:6px 12px;">¥${formatMoney(budget!.budget_used)}</td></tr>
      <tr><td style="padding:6px 12px;color:#6b7280;">剩余</td><td style="padding:6px 12px;">¥${formatMoney(budget!.budget_available)}</td></tr>
      <tr><td style="padding:6px 12px;color:#6b7280;">状态</td><td style="padding:6px 12px;">${budgetStatusLabel(budget!.status)}</td></tr>
    </table>` : ''

  const html = `<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>采购需求报告</title>
<style>body{font-family:"Microsoft YaHei","PingFang SC",sans-serif;padding:40px;color:#111827;max-width:800px;margin:0 auto;}
h1{color:#0F3B3E;font-size:22px;border-bottom:2px solid #0F3B3E;padding-bottom:8px;}
h3{color:#0F3B3E;font-size:16px;margin:24px 0 12px;}
table{width:100%;border-collapse:collapse;font-size:13px;}
.tag{display:inline-block;padding:2px 8px;border-radius:4px;font-size:12px;margin-right:4px;}
.tag-success{background:#d1fae5;color:#065f46;}
.tag-warning{background:#fef3c7;color:#92400e;}
.tag-danger{background:#fee2e2;color:#991b1b;}
.meta{color:#6b7280;font-size:12px;margin-top:32px;text-align:center;border-top:1px solid #eee;padding-top:12px;}
</style></head><body>
<h1>📋 采购需求报告</h1>
<p style="color:#6b7280;font-size:13px;">生成时间：${new Date().toLocaleString('zh-CN')}</p>

<h3>基本信息</h3>
<table>
  <tr><td style="padding:6px 12px;color:#6b7280;width:120px;">需求类别</td><td style="padding:6px 12px;">${analysis.value.category}</td></tr>
  <tr><td style="padding:6px 12px;color:#6b7280;">需求描述</td><td style="padding:6px 12px;">${queryText.value}</td></tr>
  <tr><td style="padding:6px 12px;color:#6b7280;">完整度</td><td style="padding:6px 12px;">${analysis.value.completeness_score}%</td></tr>
  <tr><td style="padding:6px 12px;color:#6b7280;">置信度</td><td style="padding:6px 12px;">${confidence.value}%</td></tr>
  <tr><td style="padding:6px 12px;color:#6b7280;">摘要</td><td style="padding:6px 12px;">${analysis.value.summary}</td></tr>
</table>

${(analysis.value.identified_fields || []).length > 0 ? `<h3>✅ 已识别信息</h3><p>${analysis.value.identified_fields.join('、')}</p>` : ''}

${stockRows ? `<h3>📦 库存状态</h3><table><tr style="background:#f9fafb;"><th style="padding:6px 12px;text-align:left;">物品</th><th style="padding:6px 12px;text-align:left;">库存</th><th style="padding:6px 12px;text-align:left;">安全库存</th><th style="padding:6px 12px;text-align:left;">状态</th></tr>${stockRows}</table>` : ''}

${budgetHtml}

${filledRows ? `<h3>📝 补充信息</h3><table>${filledRows}</table>` : ''}

${anomalyRows ? `<h3>🔍 异常提醒</h3><table><tr style="background:#f9fafb;"><th style="padding:6px 12px;text-align:left;">级别</th><th style="padding:6px 12px;text-align:left;">类型</th><th style="padding:6px 12px;text-align:left;">描述</th><th style="padding:6px 12px;text-align:left;">建议</th></tr>${anomalyRows}</table>` : ''}

<div class="meta">采购智能 AI Agent · 需求分析报告</div>
</body></html>`

  const win = window.open('', '_blank')
  if (win) {
    win.document.write(html)
    win.document.close()
    setTimeout(() => win.print(), 300)
  }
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
  flex-shrink: 0;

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

  // 步骤间连接线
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
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes panel-slide-out {
  from {
    opacity: 1;
    transform: translateY(0);
  }
  to {
    opacity: 0;
    transform: translateY(-10px);
  }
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

// ===== 提交确认弹窗 =====
.dialog-report {
  max-height: 65vh;
  overflow-y: auto;
  padding: 4px 0;
}

.dialog-section {
  margin-bottom: 20px;

  .dialog-section-title {
    font-size: 15px;
    font-weight: 600;
    color: #0F3B3E;
    margin-bottom: 12px;
    padding-bottom: 6px;
    border-bottom: 1px solid #f3f4f6;
  }
}

.dialog-info-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px 16px;

  .dialog-info-item {
    display: flex;
    flex-direction: column;
    gap: 2px;

    .dialog-label {
      font-size: 12px;
      color: #6b7280;
    }

    .dialog-value {
      font-size: 13px;
      color: #111827;
      line-height: 1.5;
    }

    &:first-child { grid-column: 1 / -1; }
    &:nth-child(2) { grid-column: 1 / -1; }
    &:nth-child(4) { grid-column: 1 / -1; }
  }
}

.dialog-stock-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 10px;

  .dialog-stock-item {
    padding: 10px;
    border: 1px solid #e5e7eb;
    border-radius: 6px;

    .stock-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 6px;

      .stock-name {
        font-size: 13px;
        font-weight: 500;
        color: #374151;
      }
    }

    .stock-bottom {
      display: flex;
      justify-content: space-between;
      margin-top: 4px;
      font-size: 11px;
      color: #6b7280;
    }
  }
}

.dialog-budget {
  padding: 12px;
  border: 1px solid #e5e7eb;
  border-radius: 6px;

  .budget-top-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
    font-size: 13px;
    font-weight: 500;
    color: #374151;
  }

  .budget-num-row {
    display: flex;
    justify-content: space-between;
    margin-top: 6px;
    font-size: 12px;
    color: #6b7280;
  }
}

.dialog-fields-table {
  .dialog-field-row {
    display: flex;
    padding: 8px 0;
    border-bottom: 1px solid #f3f4f6;
    font-size: 13px;

    &:last-child { border-bottom: none; }

    .dialog-field-label {
      width: 180px;
      flex-shrink: 0;
      display: flex;
      align-items: center;
      gap: 6px;
      font-weight: 500;
      color: #374151;
    }

    .dialog-field-value {
      flex: 1;
      color: #111827;

      &.skipped { color: #9ca3af; font-style: italic; }
    }
  }
}

.dialog-anomaly {
  padding: 10px;
  border-radius: 6px;
  margin-bottom: 8px;
  border: 1px solid #e5e7eb;

  &.error { border-color: #fecaca; background: #fef2f2; }
  &.warning { border-color: #fde68a; background: #fffbeb; }

  .anomaly-body { margin-top: 6px; }
  .anomaly-type { margin: 0; font-size: 13px; font-weight: 600; color: #374151; }
  .anomaly-desc { margin: 3px 0 0; font-size: 12px; color: #374151; }
  .anomaly-suggest { margin: 3px 0 0; font-size: 11px; color: #6b7280; }
}

.dialog-tip {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 12px;
  background: #f0f9ff;
  border-radius: 6px;
  font-size: 12px;
  color: #0369a1;
}

.dialog-footer {
  display: flex;
  align-items: center;
}

// ===== 最终报告全屏模式 =====
.final-report {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

.final-report-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 24px;
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
  flex-shrink: 0;

  .final-report-title {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 20px;
    font-weight: 700;
    color: #0F3B3E;

    .report-icon {
      font-size: 24px;
    }
  }

  .final-report-actions {
    display: flex;
    align-items: center;
    gap: 12px;
  }
}

.final-report-body {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.report-section {
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  padding: 20px;

  .section-title {
    font-size: 16px;
    font-weight: 600;
    color: #0F3B3E;
    margin: 0 0 16px;
  }
}

.report-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

.report-field {
  display: flex;
  flex-direction: column;
  gap: 4px;

  .field-label {
    font-size: 13px;
    font-weight: 500;
    color: #6b7280;
  }

  .field-value {
    font-size: 14px;
    color: #111827;
    line-height: 1.6;
  }
}

.field-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.report-stock-card {
  padding: 14px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;

  .stock-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;

    .stock-name {
      font-size: 14px;
      font-weight: 500;
      color: #374151;
    }
  }

  .stock-numbers {
    display: flex;
    justify-content: space-between;
    margin-top: 6px;
    font-size: 12px;
    color: #6b7280;
  }
}

.report-budget-card {
  padding: 14px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;

  .budget-top {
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
    margin-top: 8px;
    font-size: 13px;
    color: #6b7280;
  }
}

.report-detail-table {
  .detail-row {
    display: flex;
    padding: 10px 0;
    border-bottom: 1px solid #f3f4f6;
    font-size: 14px;

    &:last-child { border-bottom: none; }

    .detail-label {
      width: 200px;
      flex-shrink: 0;
      display: flex;
      align-items: center;
      gap: 8px;
      font-weight: 500;
      color: #374151;
    }

    .detail-value {
      flex: 1;
      color: #111827;

      &.skipped {
        color: #9ca3af;
        font-style: italic;
      }
    }
  }
}

.anomaly-card {
  padding: 12px;
  border-radius: 8px;
  margin-bottom: 8px;
  border: 1px solid #e5e7eb;

  &.error { border-color: #fecaca; background: #fef2f2; }
  &.warning { border-color: #fde68a; background: #fffbeb; }

  .anomaly-body { margin-top: 8px; }
  .anomaly-type { margin: 0; font-size: 14px; font-weight: 600; color: #374151; }
  .anomaly-desc { margin: 4px 0 0; font-size: 13px; color: #374151; }
  .anomaly-suggest { margin: 4px 0 0; font-size: 12px; color: #6b7280; }
}

.report-tip {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 12px 16px;
  background: #f0f9ff;
  border-radius: 8px;
  font-size: 13px;
  color: #0369a1;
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
