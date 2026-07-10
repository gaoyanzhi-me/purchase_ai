export interface ScoreDimension {
  name: string
  label: string
  score: number
  max_score: number
  weight: number
  comment: string
}

export interface SupplierEvaluation {
  supplier_id: string
  supplier_name: string
  total_score: number
  rank: number
  dimensions: ScoreDimension[]
  risks: RiskItem[]
  recommendation: string
}

export interface RiskItem {
  type: string
  description: string
  level: 'critical' | 'high' | 'medium' | 'low'
  impact: string
}

export interface SupplierRankItem {
  supplier_id: string
  supplier_name: string
  total_score: number
  rank: number
  price_score: number
  delivery_score: number
  quality_score: number
}
