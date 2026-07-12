import api from './index'

export interface MatchBatchItem {
  id: number
  batch_no: string
  session_id?: string
  status: string
  match_level: string
  overall_score: number
  report_url: string
  created_at: string
}

export interface MatchHistoryResponse {
  items: MatchBatchItem[]
  total: number
  page: number
  page_size: number
}

export interface MatchDocument {
  file_name: string
  doc_no: string
  doc_date: string
  supplier_name: string
  total_amount: number
  total_quantity: number
  extracted_fields: Record<string, unknown>
}

export interface MatchDiscrepancy {
  dimension: string
  severity: string
  description: string
  detail: string
}

export interface MatchDetailResponse {
  batch_no: string
  status: string
  match_level: string
  severity: string
  overall_score: number
  report_url: string
  report_content?: string
  documents: Record<string, MatchDocument>
  discrepancies: MatchDiscrepancy[]
  created_at: string
}

export interface MatchUploadResult {
  batch_no: string
  status: string
  match_level: string
  severity: string
  overall_score: number
  discrepancy_count: number
  report_url: string
  detailed_report?: string
  suggested_actions: string[]
}

export function getMatchHistoryApi(page = 1, pageSize = 20, sessionId?: string): Promise<MatchHistoryResponse> {
  const params: any = { page, page_size: pageSize }
  if (sessionId) {
    params.session_id = sessionId
  }
  return api.get('/match/history', { params })
}

export function getMatchDetailApi(batchNo: string): Promise<MatchDetailResponse> {
  return api.get(`/match/detail/${batchNo}`)
}

export function deleteMatchApi(batchNo: string): Promise<void> {
  return api.delete(`/match/${batchNo}`)
}

export function uploadMatchFilesApi(
  contractFile: File,
  poFile: File,
  invoiceFile: File,
  sessionId?: string
): Promise<MatchUploadResult> {
  const formData = new FormData()
  formData.append('contract_file', contractFile)
  formData.append('po_file', poFile)
  formData.append('invoice_file', invoiceFile)
  if (sessionId) {
    formData.append('session_id', sessionId)
  }

  return api.post('/match/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000,
  })
}
