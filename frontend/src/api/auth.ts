import api from './index'
import type { LoginResponse, TokenRefreshResponse, UserInfo } from '@/types/auth'

export interface LoginParams {
  username: string
  password: string
}

/**
 * 将后端 snake_case 响应兼容转换为 camelCase
 * 用于兼容新旧后端响应格式（防御性）
 */
function toCamelCase(obj: unknown): unknown {
  if (obj === null || obj === undefined) return obj
  if (Array.isArray(obj)) return obj.map(toCamelCase)
  if (typeof obj !== 'object') return obj

  const result: Record<string, unknown> = {}
  for (const [key, value] of Object.entries(obj as Record<string, unknown>)) {
    const camelKey = key.replace(/_([a-z])/g, (_, letter) => letter.toUpperCase())
    result[camelKey] = toCamelCase(value)
  }
  return result
}

/** 登录 — 请求体 snake_case/camelCase 后端均兼容，响应统一转 camelCase */
export async function loginApi(params: LoginParams): Promise<LoginResponse> {
  const response = await api.post('/auth/login', params)
  return toCamelCase(response) as LoginResponse
}

/** 刷新 Token — 请求体 camelCase，响应统一转 camelCase */
export async function refreshTokenApi(refreshToken: string): Promise<TokenRefreshResponse> {
  const response = await api.post('/auth/refresh', { refreshToken })
  return toCamelCase(response) as TokenRefreshResponse
}

/** 退出登录 — 发送 refreshToken（可选），让后端撤销 */
export async function logoutApi(refreshToken?: string): Promise<void> {
  await api.post('/auth/logout', { refreshToken: refreshToken ?? null })
}

/** 获取当前用户信息 — 响应统一转 camelCase */
export async function getMeApi(): Promise<UserInfo> {
  const response = await api.get('/auth/me')
  return toCamelCase(response) as UserInfo
}
