import api from './index'

export interface ChatParams {
  message: string
  session_id?: string
}

export function sendMessageApi(params: ChatParams): Promise<any> {
  return api.post('/chat/stream', params)
}
