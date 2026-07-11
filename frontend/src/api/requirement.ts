import request from '@/utils/request'

// 需求分析状态保存请求
export interface RequirementSaveParams {
  session_id: string
  stage: string
  query_text?: string
  analysis?: Record<string, unknown> | null
  markdown_content?: string
  filled_fields?: Record<string, string>
  locked?: boolean
}

// 需求分析状态响应
export interface RequirementState {
  session_id: string
  stage: string
  query_text: string
  analysis: Record<string, unknown> | null
  markdown_content: string
  filled_fields: Record<string, string>
  locked: boolean
}

// 历史列表项
export interface RequirementHistoryItem {
  session_id: string
  title: string
  query_text: string
  stage: string
  locked: boolean
  created_at: string
  updated_at: string
}

// 历史列表响应
export interface RequirementHistoryResponse {
  items: RequirementHistoryItem[]
  total: number
  page: number
  page_size: number
}

/** 保存需求分析状态 */
export function saveRequirementStateApi(data: RequirementSaveParams) {
  return request.post<RequirementState>('/requirement/save', data)
}

/** 加载指定会话的需求分析状态 */
export function getRequirementStateApi(sessionId: string) {
  return request.get<RequirementState>(`/requirement/${sessionId}`)
}

/** 获取需求分析历史列表 */
export function getRequirementHistoryApi(page = 1, pageSize = 20) {
  return request.get<RequirementHistoryResponse>('/requirement/history/list', {
    params: { page, page_size: pageSize },
  })
}

/** 锁定需求分析会话 */
export function lockRequirementApi(sessionId: string) {
  return request.post(`/requirement/${sessionId}/lock`)
}
