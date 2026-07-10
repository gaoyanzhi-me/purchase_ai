import api from './index'

export interface ChatParams {
  message: string
  session_id?: string
}

export interface ChatHistoryItem {
  id: number
  role: string
  content: string
  summary: string
  created_at: string
}

export interface ChatHistoryResponse {
  items: ChatHistoryItem[]
  total: number
  page: number
  page_size: number
}

export function sendMessageApi(params: ChatParams): Promise<any> {
  return api.post('/chat/stream', params)
}

export function getChatHistoryApi(
  sessionId: string,
  page = 1,
  pageSize = 50
): Promise<ChatHistoryResponse> {
  return api.get('/chat/history', {
    params: { session_id: sessionId, page, page_size: pageSize },
  })
}
