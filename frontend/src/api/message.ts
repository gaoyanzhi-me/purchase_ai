import api from './index'

export interface MessageSaveParams {
  session_id: string
  role: string
  content: string
  result_data?: Record<string, unknown>
}

export interface MessageItem {
  id: string
  session_id: string
  role: string
  content: string
  result_data?: Record<string, unknown>
  created_at: string
}

export interface MessageListResponse {
  items: MessageItem[]
  total: number
  page: number
  page_size: number
}

/** 保存一条消息 */
export function saveMessageApi(params: MessageSaveParams): Promise<MessageItem> {
  return api.post('/messages', params)
}

/** 更新一条消息 */
export function updateMessageApi(messageId: string, params: Partial<MessageSaveParams>): Promise<MessageItem> {
  return api.put(`/messages/${messageId}`, params)
}

/** 获取会话的消息列表 */
export function getMessagesApi(
  sessionId: string,
  page = 1,
  pageSize = 50
): Promise<MessageListResponse> {
  return api.get(`/messages/${sessionId}`, {
    params: { page, page_size: pageSize },
  })
}
