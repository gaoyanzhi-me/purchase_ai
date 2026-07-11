import api from './index'
import type { ChatSession } from '@/types/chat'

export interface SessionListResponse {
  items: ChatSession[]
  total: number
  page: number
  page_size: number
}

export interface SessionCreateParams {
  title?: string
  category?: string
}

export function listSessionsApi(page = 1, pageSize = 50, category?: string): Promise<SessionListResponse> {
  const params: Record<string, unknown> = { page, page_size: pageSize }
  if (category) params.category = category
  return api.get('/sessions', { params })
}

export function createSessionApi(params: SessionCreateParams): Promise<{ session_id: string; title: string }> {
  return api.post('/sessions', params)
}

export function getSessionApi(sessionId: string): Promise<ChatSession> {
  return api.get(`/sessions/${sessionId}`)
}

export function deleteSessionApi(sessionId: string): Promise<{ session_id: string; deleted: boolean }> {
  return api.delete(`/sessions/${sessionId}`)
}

export function updateSessionCategoryApi(sessionId: string, category: string): Promise<{ session_id: string; category: string }> {
  return api.patch(`/sessions/${sessionId}/category`, { category })
}
