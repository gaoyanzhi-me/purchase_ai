<template>
  <div class="app-layout">
    <el-container style="height: 100vh">
      <el-aside width="260px" class="app-sidebar">
        <div class="sidebar-header">
          <div class="sidebar-logo">
            <span class="logo-icon">采</span>
          </div>
          <h3>采购智能 AI Agent</h3>
        </div>
        <div class="sidebar-new-chat">
          <el-button type="primary" :icon="Plus" class="new-chat-btn" @click="createNewChat">
            新建对话
          </el-button>
        </div>
        <div class="sidebar-section-title">会话历史</div>
        <el-scrollbar class="session-list">
          <div
            v-for="session in chatSessions"
            :key="session.id"
            :class="['session-item', { active: currentSession === session.id }]"
            @click="selectSession(session.id)"
          >
            <div class="session-title">{{ session.title }}</div>
            <div class="session-time">{{ session.time }}</div>
          </div>
        </el-scrollbar>
        <div class="sidebar-footer">
          <div class="sidebar-user">
            <el-avatar :size="32" icon="User" />
            <span class="username">{{ authStore.user?.username || '用户' }}</span>
          </div>
          <el-button text type="info" size="small" @click="handleLogout">退出</el-button>
        </div>
      </el-aside>
      <el-container>
        <el-header class="app-header">
          <div class="header-left">
            <span class="header-title">采购智能 AI Agent</span>
          </div>
          <div class="header-right">
            <el-dropdown @command="handleCommand">
              <span class="user-info">
                <el-avatar :size="32" icon="User" />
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
          <slot />
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { Plus, ChatDotSquare } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const currentRoute = computed(() => route.path)

const currentSession = ref('1')
const chatSessions = ref([
  { id: '1', title: 'Q3 办公用品采购', time: '10:35' },
  { id: '2', title: '供应商评估：打印机供应商', time: '昨天' },
  { id: '3', title: '三单匹配核对', time: '7月8日' },
])

function createNewChat() {
  currentSession.value = ''
}

function selectSession(id: string) {
  currentSession.value = id
}

async function handleLogout() {
  await authStore.logout()
  router.push('/login')
}

async function handleCommand(command: string) {
  if (command === 'logout') {
    await handleLogout()
  }
}
</script>

<style scoped lang="scss">
.app-layout {
  height: 100vh;
}

.app-sidebar {
  background-color: #ffffff;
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
    width: 32px;
    height: 32px;
    border-radius: 8px;
    background-color: #014db2;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .logo-icon {
    color: #fff;
    font-size: 16px;
    font-weight: 700;
  }

  h3 {
    color: #0a1628;
    font-size: 16px;
    font-weight: 600;
    margin: 0;
    white-space: nowrap;
  }
}

.sidebar-new-chat {
  padding: 16px;
  flex-shrink: 0;

  .new-chat-btn {
    width: 100%;
    border-radius: 8px;
  }
}

.sidebar-section-title {
  padding: 0 16px 8px;
  font-size: 12px;
  font-weight: 600;
  color: #9ca3af;
}

.session-list {
  flex: 1;
  padding: 0 12px;
  overflow-y: auto;
}

.session-item {
  padding: 12px 14px;
  border-radius: 8px;
  margin-bottom: 4px;
  cursor: pointer;
  transition: background-color 0.2s ease;

  &:hover {
    background-color: #f3f4f6;
  }

  &.active {
    background-color: #eff6ff;
  }

  .session-title {
    font-size: 14px;
    font-weight: 500;
    color: #0a1628;
    line-height: 1.4;
    margin-bottom: 4px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .session-time {
    font-size: 12px;
    color: #6b7280;
  }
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

  .username {
    font-size: 14px;
    color: #0a1628;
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
