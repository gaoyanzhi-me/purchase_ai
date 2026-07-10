import api from './index'

export interface LoginParams {
  username: string
  password: string
}

export interface LoginResult {
  user_id: number
  username: string
  email: string
  avatar: string | null
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

export interface RefreshResult {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

export interface UserInfo {
  user_id: number
  username: string
  email: string
  phone: string | null
  avatar: string | null
  is_active: boolean
  roles: string[]
  permissions: string[]
  last_login_at: string | null
  created_at: string
}

export function loginApi(params: LoginParams): Promise<LoginResult> {
  return api.post('/auth/login', params)
}

export function refreshTokenApi(refreshToken: string): Promise<RefreshResult> {
  return api.post('/auth/refresh', { refresh_token: refreshToken })
}

export function logoutApi(): Promise<void> {
  return api.post('/auth/logout')
}

export function getMeApi(): Promise<UserInfo> {
  return api.get('/auth/me')
}
