/** 登录请求 */
export interface LoginRequest {
  username: string
  password: string
}

/** 登录响应中的用户简要信息 */
export interface UserInfoItem {
  userId: number
  username: string
  role: string
}

/** 登录响应（对齐后端 camelCase） */
export interface LoginResponse {
  accessToken: string
  refreshToken: string
  tokenType: string
  expiresIn: number
  userInfo: UserInfoItem
}

/** Token 刷新请求 */
export interface TokenRefreshRequest {
  refreshToken: string
}

/** Token 刷新响应 */
export interface TokenRefreshResponse {
  accessToken: string
  refreshToken: string
  tokenType: string
  expiresIn: number
}

/** 退出登录请求 */
export interface LogoutRequest {
  refreshToken?: string
}

/** 当前用户完整信息 */
export interface UserInfo {
  userId: number
  username: string
  email: string
  phone: string | null
  avatar: string | null
  isActive: boolean
  roles: string[]
  permissions: string[]
  lastLoginAt: string | null
  createdAt: string
}
