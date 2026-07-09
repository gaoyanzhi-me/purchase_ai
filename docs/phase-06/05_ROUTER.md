# 05 路由设计

> **文档版本:** v1.0
>
> **所属阶段:** Phase 06 — Frontend
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 02 全部文档 / Phase 06 02_PAGE_DESIGN.md / Phase 06 04_PINIA.md
>
> **冻结原则:** 本文档定义的路由表、导航守卫逻辑为最终版本。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增路由（固定 3 条路由：/login, /chat, /）。
严禁修改路由路径。
严禁修改导航守卫逻辑。
严禁修改路由元信息（meta）字段定义。
严禁在路由配置中包含业务逻辑。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台前端路由完整设计，包括：

- 路由表定义（3 条路由）
- 导航守卫（全局前置守卫 + Token 校验 + 自动刷新）
- 路由元信息（meta）
- 路由懒加载策略
- 路由跳转规则
- 路由流程 Mermaid 图

---

## 2. 路由表

### 2.1 完整路由表

```typescript
// frontend/src/router/index.ts

import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

/**
 * 路由元信息类型
 */
declare module 'vue-router' {
  interface RouteMeta {
    /** 页面标题 */
    title: string
    /** 是否需要认证 */
    requiresAuth: boolean
    /** 是否需要已登录（已登录则重定向到 /chat） */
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
      guestOnly: true,   // 已登录用户访问则重定向到 /chat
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
    name: 'NotFound',
    redirect: '/chat',
  },
]
```

### 2.2 路由可视化

```
/ ────────────→ /chat（自动重定向）
/login ────────→ LoginView（无需登录，guest only）
/chat ─────────→ ChatView（需要登录）
/:pathMatch(*) ─→ /chat（404 兜底重定向）
```

### 2.3 路由懒加载

所有页面组件使用动态 import，构建时自动拆分为独立 chunk：

```
构建产物:
  LoginView.{hash}.js   ← /login 页面
  ChatView.{hash}.js    ← /chat 页面
  app.{hash}.js         ← 公共入口 + 路由配置
```

---

## 3. 路由创建与导航守卫

### 3.1 创建 Router 实例

```typescript
// frontend/src/router/index.ts（续）

const router = createRouter({
  history: createWebHistory(),
  routes,
  // 路由切换后滚动到顶部
  scrollBehavior() {
    return { top: 0 }
  },
})
```

### 3.2 全局前置守卫（核心逻辑）

```typescript
/**
 * 全局前置守卫
 *
 * 职责:
 * 1. Token 有效性校验
 * 2. 已登录用户访问 /login → 重定向到 /chat
 * 3. 未登录用户访问 /chat → 重定向到 /login
 * 4. Token 过期 → 自动尝试刷新
 *
 * 执行顺序:
 * 1. 检查路由是否需要认证
 * 2. 读取 authStore 中的 Token
 * 3. 如果有 Token → 校验有效性
 * 4. 如果无 Token → 根据路由 meta 决定放行或拦截
 */
router.beforeEach(async (to, _from, next) => {
  // 设置页面标题
  document.title = to.meta.title || '采购智能 AI Agent 平台'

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

  // 2a. 无 Token → 跳转登录页
  if (!authStore.isLoggedIn) {
    next({ path: '/login', query: { redirect: to.fullPath } })
    return
  }

  // 2b. 有 Token，校验有效性
  // 通过尝试获取用户信息来验证 Token 是否真正有效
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
```

### 3.3 全局后置守卫

```typescript
// 全局后置守卫：路由切换完成后的清理工作
router.afterEach(() => {
  // 关闭全局加载
  const appStore = useAppStore()
  appStore.setGlobalLoading(false)
})
```

### 3.4 完整路由模块导出

```typescript
export default router
```

---

## 4. 导航守卫流程

```mermaid
flowchart TD
    START[用户访问 URL] --> CHECK_META{路由 requiresAuth?}

    CHECK_META -->|否| GUEST{路由 guestOnly?}
    GUEST -->|是| LOGGED{已登录?}
    LOGGED -->|是| REDIRECT_CHAT[重定向 /chat]
    LOGGED -->|否| ALLOW[放行]
    GUEST -->|否| ALLOW

    CHECK_META -->|是| HAS_TOKEN{有 Token?}
    HAS_TOKEN -->|否| REDIRECT_LOGIN[重定向 /login<br/>携带 redirect 参数]
    HAS_TOKEN -->|是| HAS_USER{有用户信息?}
    HAS_USER -->|是| ALLOW_AUTH[放行]
    HAS_USER -->|否| FETCH_USER[调用 fetchUserInfo]

    FETCH_USER --> FETCH_OK{获取成功?}
    FETCH_OK -->|是| ALLOW_AUTH
    FETCH_OK -->|否| TRY_REFRESH[调用 tryRefresh]

    TRY_REFRESH --> REFRESH_OK{刷新成功?}
    REFRESH_OK -->|是| FETCH_USER2[重试 fetchUserInfo]
    FETCH_USER2 --> FETCH_OK2{获取成功?}
    FETCH_OK2 -->|是| ALLOW_AUTH
    FETCH_OK2 -->|否| CLEAR[清空 Token]
    REFRESH_OK -->|否| CLEAR

    CLEAR --> REDIRECT_LOGIN
```

---

## 5. 路由跳转规则

### 5.1 编程式导航

```typescript
// 登录成功后跳转
router.push('/chat')

// 登出后跳转
router.push('/login')

// 携带 redirect 参数（登录后返回原页面）
router.push({ path: '/login', query: { redirect: '/chat?session=xxx' } })

// 登录成功后跳回原页面
const redirect = route.query.redirect as string
router.push(redirect || '/chat')
```

### 5.2 禁止的跳转方式

```
严禁使用 window.location.href（会刷新整个 SPA）
严禁使用 <a href="..."> 进行页面跳转（使用 <router-link> 或 router.push）
严禁在 Store 的 Action 中直接操作 router（通过回调或 Promise 返回结果）
```

---

## 6. 路由元信息

### 6.1 meta 字段定义

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `title` | `string` | 是 | 页面标题，显示在浏览器标签页 |
| `requiresAuth` | `boolean` | 是 | 是否需要登录认证 |
| `guestOnly` | `boolean` | 是 | 是否仅未登录用户可访问 |

### 6.2 meta 使用示例

```vue
<!-- 在组件中获取路由 meta -->
<script setup lang="ts">
import { useRoute } from 'vue-router'

const route = useRoute()
console.log(route.meta.title)       // "采购智能 AI Agent"
console.log(route.meta.requiresAuth) // true
</script>
```

---

## 7. 路由与 Store 的协作

### 7.1 authStore 与路由守卫

```mermaid
sequenceDiagram
    participant User
    participant Router
    participant AuthStore
    participant API

    User->>Router: 访问 /chat
    Router->>AuthStore: 读取 isLoggedIn
    alt 无 Token
        AuthStore-->>Router: false
        Router->>User: 重定向 /login
    end
    alt 有 Token 但无 user
        AuthStore-->>Router: user === null
        Router->>AuthStore: fetchUserInfo()
        AuthStore->>API: GET /api/v1/auth/me
        alt 成功
            API-->>AuthStore: UserInfo
            Router->>User: 渲染 /chat
        end
        alt Token 过期
            API-->>AuthStore: 401
            AuthStore->>AuthStore: tryRefresh()
            alt 刷新成功
                AuthStore->>API: GET /api/v1/auth/me
                API-->>AuthStore: UserInfo
                Router->>User: 渲染 /chat
            end
            alt 刷新失败
                AuthStore->>AuthStore: clearAuth()
                Router->>User: 重定向 /login
            end
        end
    end
```

### 7.2 chatStore 与路由

```
路由切换不自动触发 chatStore 重置。
ChatView 组件在 onMounted 时从 chatStore 恢复上一次会话状态。
新建会话通过 chatStore.createNewSession() 而非路由切换实现。
```

---

## 8. 边界情况处理

| 场景 | 处理 |
|------|------|
| 直接访问 `/chat` 未登录 | 重定向到 `/login?redirect=/chat` |
| 已登录访问 `/login` | 重定向到 `/chat` |
| Token 在路由守卫中过期 | 自动刷新，失败则跳转登录 |
| 访问不存在的路由 | 重定向到 `/chat`（已登录）或 `/login`（未登录） |
| 刷新页面（F5） | 路由守卫重新校验 Token + 加载用户信息 |
| 多 Tab 同时登录 | 每个 Tab 独立维护 Token，互不影响 |
| 浏览器后退按钮 | Vue Router 正常处理，不重置对话状态 |
| 路由切换时全局加载 | afterEach 钩子自动关闭全局加载 |

---

## 9. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整路由设计 |
