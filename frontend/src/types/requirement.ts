export interface RequirementResult {
  category: string
  is_clear: boolean
  completeness_score: number
  clarification_items: ClarificationItem[]
  anomalies: AnomalyItem[]
  summary: string
}

export interface ClarificationItem {
  id: string
  field: string
  question: string
  importance: 'critical' | 'high' | 'medium'
  current_value: string | null
}

export interface AnomalyItem {
  type: string
  description: string
  severity: 'warning' | 'error'
  suggestion: string
}

export interface StockOverview {
  item_name: string
  current_stock: number
  safety_stock: number
  status: 'sufficient' | 'low' | 'critical'
}

export interface BudgetStatus {
  department: string
  budget_total: number
  budget_used: number
  budget_available: number
  usage_rate: number
  status: 'available' | 'insufficient' | 'exceeded'
}
