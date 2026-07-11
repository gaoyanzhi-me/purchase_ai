<template>
  <div class="app-layout">
    <!-- 第一栏：左侧常驻菜单栏 -->
    <aside class="menu-bar">
      <!-- Logo -->
      <div class="menu-logo" @click="router.push('/chat')">
        <span class="logo-icon">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 2L2 7l10 5 10-5-10-5z"/>
            <path d="M2 17l10 5 10-5"/>
            <path d="M2 12l10 5 10-5"/>
          </svg>
        </span>
        <span class="logo-text">采购智能 AI Agent</span>
      </div>

      <!-- 导航菜单 -->
      <nav class="menu-nav">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          :class="['menu-item', { active: isActive(item.path) }]"
        >
          <span class="menu-icon-wrap" v-html="item.svg"></span>
          <span class="menu-label">{{ item.label }}</span>
        </router-link>
      </nav>

      <!-- 底部用户 -->
      <div class="menu-footer">
        <div class="footer-user">
          <el-avatar :size="32" :src="avatarUrl" />
          <div class="footer-info">
            <span class="footer-name">{{ authStore.user?.username || '用户' }}</span>
            <span class="footer-role">采购专员</span>
          </div>
        </div>
        <el-button text class="footer-logout" @click="handleLogout">
          <el-icon :size="16"><SwitchButton /></el-icon>
        </el-button>
      </div>
    </aside>

    <!-- 第二栏：可折叠历史面板（聊天页 + 需求分析页 + 供应商页 + 匹配页） -->
    <transition name="session-slide">
      <div v-if="showSidePanel && !appStore.sessionListCollapsed" class="session-panel">
        <SessionList
          v-if="showChatSessionList"
          :sessions="chatSessions"
          :current-session-id="sessionStore.currentSessionId"
          :loading="sessionLoading"
          :show-category-filter="true"
          :active-category="activeCategory"
          @new-session="handleNewSession"
          @select-session="handleSelectSession"
          @delete-session="handleDeleteSession"
          @refresh="loadChatSessions"
          @filter-category="handleFilterCategory"
        />
        <RequirementHistoryPanel
          v-else-if="showRequirementHistory"
          :items="reqStore.historyList"
          :current-session-id="reqStore.currentSessionId"
          :loading="reqStore.historyLoading"
          @new-analysis="handleNewRequirement"
          @select-item="handleSelectRequirement"
          @delete-item="handleDeleteRequirement"
          @refresh="reqStore.loadHistory()"
        />
        <SupplierHistoryPanel
          v-else-if="showSupplierHistory"
          :items="supplierStore.historyList"
          :current-session-id="supplierStore.currentSessionId"
          :loading="supplierStore.historyLoading"
          @new-evaluation="handleNewSupplierEvaluation"
          @select-item="handleSelectSupplierEvaluation"
          @delete-item="handleDeleteSupplier"
          @refresh="supplierStore.loadHistory()"
        />
        <SessionList
          v-else-if="showBusinessSessionList"
          :sessions="businessSessions"
          :current-session-id="sessionStore.currentSessionId"
          :loading="sessionLoading"
          :show-category-filter="false"
          @new-session="handleNewBusinessSession"
          @select-session="handleSelectSession"
          @delete-session="handleDeleteSession"
          @refresh="loadBusinessSessions"
        />
      </div>
    </transition>

    <!-- 历史面板折叠/展开按钮（聊天页 + 需求分析页） -->
    <div v-if="showSidePanel" class="session-toggle" @click="appStore.toggleSessionList()">
      <el-icon :size="14">
        <Fold v-if="!appStore.sessionListCollapsed" />
        <Expand v-else />
      </el-icon>
    </div>

    <!-- 第三栏：右侧内容区 -->
    <main class="content-area">
      <!-- 顶部条 -->
      <header class="content-header">
        <div class="header-left">
          <span class="header-title">{{ currentPageTitle }}</span>
        </div>
        <div class="header-right">
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-avatar :size="28" :src="avatarUrl" />
              <span class="username">{{ authStore.user?.username || '用户' }}</span>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <!-- 内容区 -->
      <div class="content-body">
        <router-view />
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { SwitchButton, Fold, Expand } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { useChatStore } from '@/stores/chat'
import { useAppStore } from '@/stores/app'
import SessionList from '@/components/chat/SessionList.vue'
import RequirementHistoryPanel from '@/components/requirement/RequirementHistoryPanel.vue'
import SupplierHistoryPanel from '@/components/supplier/SupplierHistoryPanel.vue'
import { useRequirementStore } from '@/stores/requirement'
import { useSupplierStore } from '@/stores/supplier'
import { listSessionsApi, deleteSessionApi } from '@/api/session'
import type { HistoryPanelItem } from '@/stores/requirement'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const sessionStore = useChatStore()
const appStore = useAppStore()
const reqStore = useRequirementStore()
const supplierStore = useSupplierStore()
const sessionLoading = ref(false)

const navItems = [
  {
    path: '/chat',
    label: 'AI 对话',
    svg: '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M9 10a1 1 0 012 0v4"/><path d="M15 10a1 1 0 00-2 0v4"/><path d="M9 16c0 0 1.5-2 3-2s3 2 3 2"/></svg>',
  },
  {
    path: '/requirement',
    label: '需求分析',
    svg: '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="9" y1="9" x2="15" y2="9"/><line x1="9" y1="13" x2="15" y2="13"/><line x1="9" y1="17" x2="12" y2="17"/><path d="M7 7h10v4H7z" stroke-width="1"/></svg>',
  },
  {
    path: '/supplier',
    label: '供应商评估',
    svg: '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 00-3-3.87"/><path d="M16 3.13a4 4 0 010 7.75"/><path d="M12 7l-1 3 2.5 1.5L12 13l1 3" stroke-width="1"/></svg>',
  },
  {
    path: '/match',
    label: '三单匹配',
    svg: '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="12" x2="16" y2="12"/><line x1="8" y1="16" x2="16" y2="16"/><line x1="8" y1="8" x2="10" y2="8" stroke-width="1.2"/><path d="M8 20l3-3 2 2 3-4" stroke-width="1.2"/></svg>',
  },
]

const showChatSessionList = computed(() => route.path === '/chat')
const showRequirementHistory = computed(() => route.path === '/requirement')
const showSupplierHistory = computed(() => route.path === '/supplier')
const showBusinessSessionList = computed(() => route.path === '/match')
const showSidePanel = computed(() => showChatSessionList.value || showRequirementHistory.value || showSupplierHistory.value || showBusinessSessionList.value)

const activeCategory = ref('')
const businessSessions = ref<any[]>([])

const routeCategoryMap: Record<string, string> = {
  '/match': 'match',
}

const currentRouteCategory = computed(() => routeCategoryMap[route.path] || '')

const currentPageTitle = computed(() => {
  const item = navItems.find(n => n.path === route.path)
  return item?.label || '采购智能 AI Agent'
})

const avatarUrl = computed(() => {
  const name = encodeURIComponent(authStore.user?.username || '用户')
  return `https://ui-avatars.com/api/?name=${name}&background=0F3B3E&color=fff&size=64&bold=true`
})

function isActive(path: string): boolean {
  return route.path === path
}

const chatSessions = computed(() => {
  if (!activeCategory.value) return sessionStore.sessions
  return sessionStore.sessions.filter(s => s.category === activeCategory.value)
})

async function loadSessions() {
  sessionLoading.value = true
  try {
    const res = await listSessionsApi()
    sessionStore.sessions = res.items.map(item => ({
      session_id: item.session_id,
      title: item.title || '新对话',
      category: item.category || 'chat',
      message_count: item.message_count || 0,
      last_message: item.last_message || '',
      created_at: item.created_at || '',
      last_active_at: item.last_message_at || item.updated_at || '',
    }))
  } catch {
    // Silent fail on session load
  } finally {
    sessionLoading.value = false
  }
}

async function loadChatSessions() {
  activeCategory.value = ''
  await loadSessions()
}

async function loadBusinessSessions() {
  if (!currentRouteCategory.value) return
  sessionLoading.value = true
  try {
    const res = await listSessionsApi(1, 50, currentRouteCategory.value)
    businessSessions.value = res.items.map(item => ({
      session_id: item.session_id,
      title: item.title || '新对话',
      category: item.category || currentRouteCategory.value,
      message_count: item.message_count || 0,
      last_message: item.last_message || '',
      created_at: item.created_at || '',
      last_active_at: item.last_message_at || item.updated_at || '',
    }))
  } catch {
    // Silent fail
  } finally {
    sessionLoading.value = false
  }
}

function handleFilterCategory(category: string) {
  activeCategory.value = category
}

function handleNewSession() {
  sessionStore.createNewSession('chat')
  router.push('/chat')
}

function handleNewBusinessSession() {
  const category = currentRouteCategory.value || 'chat'
  sessionStore.createNewSession(category)
}

function handleSelectSession(sessionId: string) {
  sessionStore.switchSession(sessionId)
}

async function handleDeleteSession(sessionId: string) {
  try {
    await ElMessageBox.confirm('确定删除该会话？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await deleteSessionApi(sessionId)
    sessionStore.sessions = sessionStore.sessions.filter(s => s.session_id !== sessionId)
    if (sessionStore.currentSessionId === sessionId) {
      sessionStore.createNewSession()
    }
    ElMessage.success('会话已删除')
  } catch {
    // Cancelled
  }
}

async function handleLogout() {
  try {
    await authStore.logout()
    ElMessage.success('已退出登录')
  } catch (error: any) {
    ElMessage.error(error?.message || '退出登录失败')
  } finally {
    router.push('/login')
  }
}

function handleCommand(command: string) {
  if (command === 'logout') handleLogout()
}

function handleNewRequirement() {
  reqStore.setCurrentSessionId('')
  // RequirementView watches currentSessionId and resets on empty
}

function handleSelectRequirement(item: HistoryPanelItem) {
  reqStore.setCurrentSessionId(item.session_id)
}

function handleNewSupplierEvaluation() {
  supplierStore.setCurrentSessionId('')
  // SupplierView watches currentSessionId and resets on empty
}

function handleSelectSupplierEvaluation(item: { session_id: string }) {
  supplierStore.setCurrentSessionId(item.session_id)
}

async function handleDeleteRequirement(sessionId: string) {
  try {
    await ElMessageBox.confirm('确定删除该分析记录？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await deleteSessionApi(sessionId)
    // 从历史列表中移除
    reqStore.historyList = reqStore.historyList.filter(s => s.session_id !== sessionId)
    // 如果删除的是当前选中的，清空选中
    if (reqStore.currentSessionId === sessionId) {
      reqStore.setCurrentSessionId('')
    }
    ElMessage.success('已删除')
  } catch {
    // Cancelled
  }
}

async function handleDeleteSupplier(sessionId: string) {
  try {
    await ElMessageBox.confirm('确定删除该评估记录？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await deleteSessionApi(sessionId)
    // 从历史列表中移除
    supplierStore.historyList = supplierStore.historyList.filter(s => s.session_id !== sessionId)
    // 如果删除的是当前选中的，清空选中
    if (supplierStore.currentSessionId === sessionId) {
      supplierStore.setCurrentSessionId('')
    }
    ElMessage.success('已删除')
  } catch {
    // Cancelled
  }
}

// 进入聊天页时加载会话列表
watch(showChatSessionList, (visible) => {
  if (visible) {
    loadSessions()
  }
}, { immediate: true })

// 进入需求分析页时加载历史列表
watch(showRequirementHistory, (visible) => {
  if (visible) {
    reqStore.loadHistory()
  }
}, { immediate: true })

// 进入供应商评估页时加载历史列表
watch(showSupplierHistory, (visible) => {
  if (visible) {
    supplierStore.loadHistory()
  }
}, { immediate: true })

// 进入匹配页时加载对应分类的会话列表
watch(showBusinessSessionList, (visible) => {
  if (visible) {
    loadBusinessSessions()
  }
}, { immediate: true })

onMounted(() => {
  if (showChatSessionList.value) {
    loadSessions()
  }
  if (showRequirementHistory.value) {
    reqStore.loadHistory()
  }
  if (showSupplierHistory.value) {
    supplierStore.loadHistory()
  }
  if (showBusinessSessionList.value) {
    loadBusinessSessions()
  }
})
</script>

<style scoped lang="scss">
.app-layout {
  display: flex;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
}

/* ===== 第一栏：菜单栏（墨玉绿主框架） ===== */
.menu-bar {
  width: 200px;
  flex-shrink: 0;
  background: linear-gradient(180deg, #0F3B3E 0%, #0A2A2C 100%);
  display: flex;
  flex-direction: column;
  padding: 16px 0;
  z-index: 100;
  border-right: 1px solid rgba(255, 255, 255, 0.08);
}

.menu-logo {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 16px;
  margin-bottom: 20px;
  cursor: pointer;

  .logo-icon {
    width: 36px;
    height: 36px;
    border-radius: 8px;
    background: linear-gradient(135deg, #F97316 0%, #FB923C 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: 0 2px 8px rgba(249, 115, 22, 0.3);
  }

  .logo-text {
    color: #FFFFFF;
    font-size: 13px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
}

.menu-nav {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
  width: 100%;
  padding: 0 10px;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 8px;
  text-decoration: none;
  color: #B8C7C8;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.15s;
  cursor: pointer;
  border: none;
  border-left: 3px solid transparent;
  background: transparent;
  min-height: 44px;

  &:hover {
    background: rgba(255, 255, 255, 0.06);
    color: #FFFFFF;
  }

  &.active {
    background: rgba(249, 115, 22, 0.16);
    border-left: 3px solid #F97316;
    color: #FFFFFF;
    box-shadow: 0 2px 8px rgba(249, 115, 22, 0.18);
  }

  .menu-label {
    white-space: nowrap;
  }

  .menu-icon-wrap {
    width: 20px;
    height: 20px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
}

.menu-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.footer-user {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.footer-info {
  display: flex;
  flex-direction: column;
  min-width: 0;

  .footer-name {
    font-size: 13px;
    color: #FFFFFF;
    font-weight: 500;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .footer-role {
    font-size: 11px;
    color: #8AA0A1;
  }
}

.footer-logout {
  color: #8AA0A1;
  padding: 6px;
  flex-shrink: 0;

  &:hover {
    color: #F97316;
  }
}

/* ===== 第二栏：会话历史 ===== */
.session-panel {
  width: 280px;
  flex-shrink: 0;
  background: #fff;
  border-right: 1px solid #E5E7EB;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.session-toggle {
  width: 20px;
  flex-shrink: 0;
  background: #F8FAFB;
  border-right: 1px solid #E5E7EB;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: #9CA3AF;
  transition: all 0.15s;

  &:hover {
    background: #E7EBEB;
    color: #0F3B3E;
  }
}

/* session-slide transition */
.session-slide-enter-active,
.session-slide-leave-active {
  transition: width 0.25s ease, opacity 0.25s ease;
  overflow: hidden;
}

.session-slide-enter-from,
.session-slide-leave-to {
  width: 0;
  opacity: 0;
}

/* ===== 第三栏：内容区 ===== */
.content-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: #F8FAFB;
}

.content-header {
  height: 56px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  border-bottom: 1px solid #E5E7EB;
  padding: 0 24px;
}

.header-title {
  font-size: 16px;
  font-weight: 600;
  color: #0F3B3E;
}

.header-right {
  display: flex;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;

  .username {
    font-size: 14px;
    color: #374151;
  }
}

.content-body {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
</style>
