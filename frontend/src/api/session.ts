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
}

export function listSessionsApi(page = 1, pageSize = 50): Promise<SessionListResponse> {
  return api.get('/sessions', { params: { page, page_size: pageSize } })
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
