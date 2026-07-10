import api from './index'
import type { LoginResponse, TokenRefreshResponse, UserInfo } from '@/types/auth'

export interface LoginParams {
  username: string
  password: string
}

/** 登录 — 请求体 snake_case（后端兼容），响应体 camelCase */
export function loginApi(params: LoginParams): Promise<LoginResponse> {
  return api.post('/auth/login', params)
}

/** 刷新 Token — 请求体 camelCase（对齐 TokenRefreshRequest） */
export function refreshTokenApi(refreshToken: string): Promise<TokenRefreshResponse> {
  return api.post('/auth/refresh', { refreshToken })
}

/** 退出登录 — 发送 refreshToken（可选），让后端撤销 */
export function logoutApi(refreshToken?: string): Promise<void> {
  return api.post('/auth/logout', { refreshToken: refreshToken ?? null })
}

/** 获取当前用户信息 */
export function getMeApi(): Promise<UserInfo> {
  return api.get('/auth/me')
}
