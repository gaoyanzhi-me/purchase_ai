export type MessageRole = 'user' | 'assistant' | 'system' | 'tool'

export type BusinessCardType = 'requirement' | 'supplier_score' | 'match_report'

export interface BusinessCard {
  type: BusinessCardType
  title: string
  data: Record<string, unknown>
}

export interface ToolCallInfo {
  tool: string
  params: Record<string, unknown>
  result?: Record<string, unknown>
  status: 'running' | 'completed' | 'error'
}

export interface GraphNodeInfo {
  node: string
  status: 'started' | 'completed' | 'error'
}

export interface ChatMessage {
  id: string
  role: MessageRole
  content: string
  timestamp: number
  result_data?: Record<string, unknown>
  cards?: BusinessCard[]
  toolCall?: ToolCallInfo
  graphNode?: GraphNodeInfo
}

export type SSEEventType = 'token' | 'tool_call' | 'tool_result' | 'graph_node' | 'error' | 'done'

export interface SSEEvent {
  type: SSEEventType
  data: Record<string, unknown>
}

export type IntentType = 'requirement' | 'supplier' | 'three_way_match' | 'unknown'

export interface RecentMemory {
  session_id: string
  summary: string
  keywords: string
  created_at: string
}

export interface ChatSession {
  session_id: string
  title: string
  category?: string
  status?: string
  message_count: number
  last_message?: string
  last_message_at?: string
  created_at: string
  updated_at?: string
  last_active_at?: string
  requirement_state?: Record<string, unknown> | null
}

export interface ChatStreamRequest {
  message: string
  session_id: string
  attachments?: string[]
}

export interface ChatHistoryRequest {
  session_id: string
  page: number
  page_size: number
}
