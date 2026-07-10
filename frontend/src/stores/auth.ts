import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { loginApi, logoutApi, getMeApi, type LoginParams, type LoginResult } from '@/api/auth'

export interface UserInfo {
  user_id: number
  username: string
  email: string
  avatar: string | null
  roles?: string[]
  permissions?: string[]
}

export const useAuthStore = defineStore('auth', () => {
  const accessToken = ref<string>(localStorage.getItem('access_token') || '')
  const refreshToken = ref<string>(localStorage.getItem('refresh_token') || '')
  const user = ref<UserInfo | null>(null)
  const isLoadingUser = ref(false)

  // Getters
  const isLoggedIn = computed(() => accessToken.value.length > 0)
  const username = computed(() => user.value?.username || '')
  const userId = computed(() => user.value?.user_id || null)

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

  async function login(credentials: LoginParams): Promise<LoginResult> {
    const response = await loginApi(credentials)
    setToken(response.access_token, response.refresh_token)
    setUser({
      user_id: response.user_id,
      username: response.username,
      email: response.email,
      avatar: response.avatar,
    })
    return response
  }

  async function logout(): Promise<void> {
    try {
      await logoutApi()
    } finally {
      clearAuth()
    }
  }

  async function fetchUserInfo(): Promise<UserInfo | null> {
    if (!accessToken.value) return null
    isLoadingUser.value = true
    try {
      const userInfo = await getMeApi()
    setUser({
      user_id: userInfo.user_id,
      username: userInfo.username,
      email: userInfo.email,
      avatar: userInfo.avatar,
      roles: userInfo.roles || [],
      permissions: userInfo.permissions || [],
    })
      return user.value
    } catch {
      clearAuth()
      return null
    } finally {
      isLoadingUser.value = false
    }
  }

  async function tryRefresh(): Promise<boolean> {
    if (!refreshToken.value) return false
    try {
      const { refreshTokenApi } = await import('@/api/auth')
      const response = await refreshTokenApi(refreshToken.value)
      setToken(response.access_token, response.refresh_token)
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
