import axios from 'axios'
import { useAuthStore } from '@/stores/auth'
import router from '@/router'

// 扩展 AxiosRequestConfig，声明 _retry 属性
declare module 'axios' {
  interface InternalAxiosRequestConfig {
    _retry?: boolean
  }
}

let isRefreshing = false
let refreshSubscribers: Array<(token: string) => void> = []

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
})

// 请求拦截器 — 注入 Token
api.interceptors.request.use((config) => {
  const authStore = useAuthStore()
  if (authStore.accessToken) {
    config.headers.Authorization = `Bearer ${authStore.accessToken}`
  }
  return config
})

// 响应拦截器 — 自动刷新 Token
api.interceptors.response.use(
  (response) => {
    const { code, message, data } = response.data
    if (code !== 0) {
      return Promise.reject(new Error(message))
    }
    return data
  },
  async (error) => {
    const originalRequest = error.config
    const authStore = useAuthStore()

    // 提取后端返回的错误信息（非 Axios 默认的 generic message）
    const backendMessage = error.response?.data?.message

    if (error.response?.status === 401 && !originalRequest._retry) {
      if (isRefreshing) {
        return new Promise((resolve) => {
          refreshSubscribers.push((token: string) => {
            originalRequest.headers.Authorization = `Bearer ${token}`
            resolve(api(originalRequest))
          })
        })
      }

      originalRequest._retry = true
      isRefreshing = true

      const success = await authStore.tryRefresh()
      if (success) {
        refreshSubscribers.forEach((cb) => cb(authStore.accessToken))
        refreshSubscribers = []
        originalRequest.headers.Authorization = `Bearer ${authStore.accessToken}`
        isRefreshing = false
        return api(originalRequest)
      }

      isRefreshing = false
      authStore.clearAuth()
      router.push('/login')
    }

    return Promise.reject(new Error(backendMessage || error.message))
  },
)

export default api
