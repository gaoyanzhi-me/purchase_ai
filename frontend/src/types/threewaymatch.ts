export type DiscrepancyLevel = 'critical' | 'warning' | 'info'

export type MatchDimension = 'quantity' | 'amount' | 'item' | 'date'

export interface DiscrepancyItem {
  id: string
  dimension: MatchDimension
  level: DiscrepancyLevel
  description: string
  po_value: string
  receipt_value: string
  invoice_value: string
  suggestion: string
}

export interface MatchResult {
  po_id: string
  receipt_id: string
  invoice_id: string
  match_score: number
  match_status: 'matched' | 'partial' | 'mismatched'
  summary: string
  discrepancies: DiscrepancyItem[]
  action_suggestions: string[]
}

export interface MatchSummary {
  total_dimensions: number
  matched_dimensions: number
  mismatched_dimensions: number
  critical_count: number
  warning_count: number
  info_count: number
  overall_score: number
}
