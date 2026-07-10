export interface LoginRequest {
  username: string
  password: string
}

export interface LoginResponse {
  user_id: number
  username: string
  email: string
  avatar: string | null
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

export interface TokenRefreshRequest {
  refresh_token: string
}

export interface TokenRefreshResponse {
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
