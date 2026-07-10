import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'

/**
 * 路由元信息类型扩展
 */
declare module 'vue-router' {
  interface RouteMeta {
    /** 页面标题 */
    title: string
    /** 是否需要认证 */
    requiresAuth: boolean
    /** 仅未登录用户可访问（已登录则重定向到 /chat） */
    guestOnly: boolean
  }
}

/**
 * 路由表定义
 * 共 3 条有效路由 + 1 条 404 兜底
 */
const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/chat',
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/login/LoginView.vue'),
    meta: {
      title: '登录',
      requiresAuth: false,
      guestOnly: true,
    },
  },
  {
    path: '/chat',
    name: 'Chat',
    component: () => import('@/views/chat/ChatView.vue'),
    meta: {
      title: '采购智能 AI Agent',
      requiresAuth: true,
      guestOnly: false,
    },
  },
  {
    // 404 兜底
    path: '/:pathMatch(.*)*',
    redirect: '/chat',
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  // 路由切换滚动行为：前进/后退恢复位置，否则滚动到顶部
  scrollBehavior(to, _from, savedPosition) {
    if (savedPosition) {
      return savedPosition
    }
    return { top: 0 }
  },
})

/**
 * 全局前置守卫
 *
 * 职责:
 * 1. Token 有效性校验
 * 2. 已登录用户访问 /login → 重定向到 /chat
 * 3. 未登录用户访问 /chat → 重定向到 /login（携带 redirect 参数）
 * 4. Token 过期 → 自动尝试刷新
 */
router.beforeEach(async (to, _from, next) => {
  // 设置页面标题
  document.title = (to.meta.title as string) || '采购智能 AI Agent 平台'

  const authStore = useAuthStore()

  // ===== 场景 1: 访问不需要认证的页面 =====
  if (!to.meta.requiresAuth) {
    // guestOnly: 已登录用户访问 /login → 重定向到 /chat
    if (to.meta.guestOnly && authStore.isLoggedIn) {
      next('/chat')
      return
    }
    next()
    return
  }

  // ===== 场景 2: 访问需要认证的页面 =====

  // 2a. 无 Token → 跳转登录页（携带 redirect 参数）
  if (!authStore.isLoggedIn) {
    next({ path: '/login', query: { redirect: to.fullPath } })
    return
  }

  // 2b. 有 Token，校验有效性（通过 fetchUserInfo 验证 Token 是否真正有效）
  if (!authStore.user) {
    try {
      await authStore.fetchUserInfo()
    } catch {
      // Token 无效，尝试刷新
      const refreshed = await authStore.tryRefresh()
      if (refreshed) {
        // 刷新成功，重试获取用户信息
        try {
          await authStore.fetchUserInfo()
        } catch {
          // 刷新后仍失败，跳转登录
          authStore.clearAuth()
          next({ path: '/login', query: { redirect: to.fullPath } })
          return
        }
      } else {
        // 刷新失败，跳转登录
        next({ path: '/login', query: { redirect: to.fullPath } })
        return
      }
    }
  }

  // 2c. Token 有效，放行
  next()
})

/**
 * 全局后置守卫：路由切换完成后关闭全局加载状态
 */
router.afterEach(() => {
  const appStore = useAppStore()
  appStore.setGlobalLoading(false)
})

export default router
