import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { loginApi, logoutApi, getMeApi, type LoginParams } from '@/api/auth'
import type { LoginResponse, UserInfo } from '@/types/auth'

export const useAuthStore = defineStore('auth', () => {
  const accessToken = ref<string>(localStorage.getItem('access_token') || '')
  const refreshToken = ref<string>(localStorage.getItem('refresh_token') || '')
  const user = ref<UserInfo | null>(null)
  const isLoadingUser = ref(false)

  // Getters
  const isLoggedIn = computed(() => accessToken.value.length > 0)
  const username = computed(() => user.value?.username || '')
  const userId = computed(() => user.value?.userId || null)

  // Actions
  function setToken(access: string, refresh: string) {
    accessToken.value = access
    refreshToken.value = refresh
    localStorage.setItem('access_token', access)
    localStorage.setItem('refresh_token', refresh)
  }

  function setUser(userInfo: UserInfo) {
    user.value = userInfo
  }

  function clearAuth() {
    accessToken.value = ''
    refreshToken.value = ''
    user.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  }

  /**
   * 登录 — 响应改为 camelCase + 嵌套 userInfo
   * 后端: { accessToken, refreshToken, userInfo: { userId, username, role } }
   */
  async function login(credentials: LoginParams): Promise<LoginResponse> {
    const response = await loginApi(credentials)
    setToken(response.accessToken, response.refreshToken)
    // 登录响应只有简要用户信息（userId, username, role）
    // 完整的权限信息通过 fetchUserInfo 获取
    setUser({
      userId: response.userInfo.userId,
      username: response.userInfo.username,
      email: '',
      phone: null,
      avatar: null,
      isActive: true,
      roles: [response.userInfo.role],
      permissions: [],
      lastLoginAt: null,
      createdAt: '',
    })
    return response
  }

  /**
   * 退出登录 — 发送 refreshToken 让后端撤销
   */
  async function logout(): Promise<void> {
    try {
      await logoutApi(refreshToken.value || undefined)
    } finally {
      clearAuth()
    }
  }

  /**
   * 获取完整用户信息（含角色权限）
   * 响应 camelCase: { userId, username, email, phone, avatar, isActive, roles, permissions, ... }
   */
  async function fetchUserInfo(): Promise<UserInfo | null> {
    if (!accessToken.value) return null
    isLoadingUser.value = true
    try {
      const userInfo = await getMeApi()
      setUser({
        userId: userInfo.userId,
        username: userInfo.username,
        email: userInfo.email,
        phone: userInfo.phone,
        avatar: userInfo.avatar,
        isActive: userInfo.isActive,
        roles: userInfo.roles || [],
        permissions: userInfo.permissions || [],
        lastLoginAt: userInfo.lastLoginAt,
        createdAt: userInfo.createdAt,
      })
      return user.value
    } catch {
      clearAuth()
      return null
    } finally {
      isLoadingUser.value = false
    }
  }

  /**
   * 无感刷新 Token
   */
  async function tryRefresh(): Promise<boolean> {
    if (!refreshToken.value) return false
    try {
      const { refreshTokenApi } = await import('@/api/auth')
      const response = await refreshTokenApi(refreshToken.value)
      setToken(response.accessToken, response.refreshToken)
      return true
    } catch {
      clearAuth()
      return false
    }
  }

  return {
    // State
    accessToken,
    refreshToken,
    user,
    isLoadingUser,
    // Getters
    isLoggedIn,
    username,
    userId,
    // Actions
    setToken,
    setUser,
    clearAuth,
    login,
    logout,
    fetchUserInfo,
    tryRefresh,
  }
})
