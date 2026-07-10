<template>
  <div class="app-layout">
    <el-container style="height: 100vh">
      <!-- 侧边栏 -->
      <el-aside width="260px" class="app-sidebar">
        <!-- Logo -->
        <div class="sidebar-header">
          <div class="sidebar-logo">
            <span class="logo-icon">采</span>
          </div>
          <h3>采购智能 AI Agent</h3>
        </div>

        <!-- 导航菜单 -->
        <div class="sidebar-nav">
          <router-link
            v-for="item in navItems"
            :key="item.path"
            :to="item.path"
            :class="['nav-item', { active: isActive(item.path) }]"
          >
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </router-link>
        </div>

        <div class="sidebar-divider" />

        <!-- 会话列表（仅在聊天页显示） -->
        <SessionList
          v-if="showSessionList"
          :sessions="sessionStore.sessions"
          :current-session-id="sessionStore.currentSessionId"
          :loading="sessionLoading"
          @new-session="handleNewSession"
          @select-session="handleSelectSession"
          @delete-session="handleDeleteSession"
          @refresh="loadSessions"
        />

        <!-- 底部用户 -->
        <div class="sidebar-footer">
          <div class="sidebar-user">
            <el-avatar :size="32" icon="User" />
            <div class="user-text">
              <span class="username">{{ authStore.user?.username || '用户' }}</span>
              <span class="user-role">采购专员</span>
            </div>
          </div>
          <el-button text type="info" size="small" @click="handleLogout">
            <el-icon><SwitchButton /></el-icon>
          </el-button>
        </div>
      </el-aside>

      <!-- 主内容区 -->
      <el-container>
        <el-header class="app-header">
          <div class="header-left">
            <span class="header-title">{{ currentPageTitle }}</span>
          </div>
          <div class="header-right">
            <el-dropdown @command="handleCommand">
              <span class="user-info">
                <el-avatar :size="28" icon="User" />
                <span class="username">{{ authStore.user?.username || '用户' }}</span>
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="logout">退出登录</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </el-header>
        <el-main class="app-main">
          <router-view />
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import {
  ChatDotSquare, Document, UserFilled, Files, SwitchButton,
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { useChatStore } from '@/stores/chat'
import SessionList from '@/components/chat/SessionList.vue'
import { listSessionsApi, deleteSessionApi } from '@/api/session'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const sessionStore = useChatStore()
const sessionLoading = ref(false)

const navItems = [
  { path: '/chat', label: 'AI 对话', icon: 'ChatDotSquare' },
  { path: '/requirement', label: '需求分析', icon: 'Document' },
  { path: '/supplier', label: '供应商评估', icon: 'UserFilled' },
  { path: '/match', label: '三单匹配', icon: 'Files' },
]

const showSessionList = computed(() => route.path === '/chat')

const currentPageTitle = computed(() => {
  const item = navItems.find(n => n.path === route.path)
  return item?.label || '采购智能 AI Agent'
})

function isActive(path: string): boolean {
  return route.path === path
}

async function loadSessions() {
  sessionLoading.value = true
  try {
    const res = await listSessionsApi()
    sessionStore.sessions = res.items.map(item => ({
      session_id: item.session_id,
      title: item.title || '新对话',
      message_count: item.message_count || 0,
      last_message: item.last_message || '',
      created_at: item.created_at || '',
      last_active_at: item.last_message_at || item.updated_at || '',
    }))
  } catch (err) {
    // Silent fail on session load
  } finally {
    sessionLoading.value = false
  }
}

function handleNewSession() {
  sessionStore.createNewSession()
  router.push('/chat')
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
  await authStore.logout()
  router.push('/login')
}

function handleCommand(command: string) {
  if (command === 'logout') handleLogout()
}

onMounted(() => {
  loadSessions()
})
</script>

<style scoped lang="scss">
.app-layout {
  height: 100vh;
}

.app-sidebar {
  background: #fff;
  border-right: 1px solid #e5e7eb;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.sidebar-header {
  height: 56px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 16px;
  border-bottom: 1px solid #f3f4f6;
  flex-shrink: 0;

  .sidebar-logo {
    width: 32px; height: 32px;
    border-radius: 8px;
    background: #014db2;
    display: flex; align-items: center; justify-content: center;
  }

  .logo-icon {
    color: #fff;
    font-size: 16px;
    font-weight: 700;
  }

  h3 {
    color: #0a1628;
    font-size: 15px;
    font-weight: 600;
    margin: 0;
    white-space: nowrap;
  }
}

.sidebar-nav {
  padding: 12px 8px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 8px;
  text-decoration: none;
  color: #6b7280;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.15s;

  &:hover {
    background: #f3f4f6;
    color: #374151;
  }

  &.active {
    background: #eff6ff;
    color: #014db2;
  }
}

.sidebar-divider {
  height: 1px;
  background: #e5e7eb;
  margin: 4px 12px;
  flex-shrink: 0;
}

.sidebar-footer {
  height: 56px;
  border-top: 1px solid #e5e7eb;
  padding: 0 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-shrink: 0;

  .sidebar-user {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .user-text {
    display: flex;
    flex-direction: column;

    .username {
      font-size: 14px;
      color: #0a1628;
      font-weight: 500;
    }

    .user-role {
      font-size: 11px;
      color: #9ca3af;
    }
  }
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
  padding: 0 24px;
  height: 56px;
}

.header-title {
  font-size: 16px;
  font-weight: 600;
  color: #0a1628;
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

.app-main {
  background: #f9f9f9;
  padding: 0;
  overflow: hidden;
}
</style>
