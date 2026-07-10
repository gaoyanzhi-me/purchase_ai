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
    /** 导航栏图标 */
    icon?: string
  }
}

/**
 * 路由表定义
 * 使用嵌套路由：AppLayout 作为父级布局，所有业务页面作为子路由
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
    path: '/',
    component: () => import('@/components/layout/AppLayout.vue'),
    meta: {
      title: '采购智能 AI Agent 平台',
      requiresAuth: true,
      guestOnly: false,
    },
    children: [
      {
        path: 'chat',
        name: 'Chat',
        component: () => import('@/views/chat/ChatView.vue'),
        meta: {
          title: 'AI 对话',
          requiresAuth: true,
          guestOnly: false,
          icon: 'ChatDotSquare',
        },
      },
      {
        path: 'requirement',
        name: 'Requirement',
        component: () => import('@/views/requirement/RequirementView.vue'),
        meta: {
          title: '需求分析',
          requiresAuth: true,
          guestOnly: false,
          icon: 'Document',
        },
      },
      {
        path: 'supplier',
        name: 'Supplier',
        component: () => import('@/views/supplier/SupplierView.vue'),
        meta: {
          title: '供应商评估',
          requiresAuth: true,
          guestOnly: false,
          icon: 'UserFilled',
        },
      },
      {
        path: 'match',
        name: 'Match',
        component: () => import('@/views/match/MatchView.vue'),
        meta: {
          title: '三单匹配',
          requiresAuth: true,
          guestOnly: false,
          icon: 'Files',
        },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/chat',
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, _from, savedPosition) {
    if (savedPosition) {
      return savedPosition
    }
    return { top: 0 }
  },
})

/**
 * 全局前置守卫
 */
router.beforeEach(async (to, _from, next) => {
  document.title = (to.meta.title as string) || '采购智能 AI Agent 平台'

  const authStore = useAuthStore()

  if (!to.meta.requiresAuth) {
    if (to.meta.guestOnly && authStore.isLoggedIn) {
      next('/chat')
      return
    }
    next()
    return
  }

  if (!authStore.isLoggedIn) {
    next({ path: '/login', query: { redirect: to.fullPath } })
    return
  }

  if (!authStore.user) {
    try {
      await authStore.fetchUserInfo()
    } catch {
      const refreshed = await authStore.tryRefresh()
      if (refreshed) {
        try {
          await authStore.fetchUserInfo()
        } catch {
          authStore.clearAuth()
          next({ path: '/login', query: { redirect: to.fullPath } })
          return
        }
      } else {
        next({ path: '/login', query: { redirect: to.fullPath } })
        return
      }
    }
  }

  next()
})

router.afterEach(() => {
  const appStore = useAppStore()
  appStore.setGlobalLoading(false)
})

export default router
