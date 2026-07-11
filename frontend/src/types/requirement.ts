// 需求分析类型定义

/** 缺失字段项 */
export interface MissingFieldItem {
  field: string
  question: string
  level: 'required' | 'recommended' | 'optional'
  answer: string
}

/** 异常项 */
export interface AnomalyItem {
  type: string
  severity: 'error' | 'warning'
  description: string
  suggestion: string
}

/** 预算数据 */
export interface BudgetData {
  department: string
  budget_total: number
  budget_used: number
  budget_available: number
  usage_rate: number
  status: 'available' | 'insufficient' | 'exceeded'
}

/** 库存项 */
export interface StockItem {
  item_name: string
  current_stock: number
  safety_stock: number
  status: 'sufficient' | 'low' | 'critical'
}

/** 结构化分析结果（后端 structured_data 直接对应） */
export interface StructuredAnalysisResult {
  category: string
  is_clear: boolean
  completeness_score: number
  identified_fields: string[]
  missing_fields: MissingFieldItem[]
  anomalies: AnomalyItem[]
  budget: BudgetData
  stock: StockItem[]
  summary: string
}
