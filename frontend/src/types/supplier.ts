export interface ScoreDimension {
  name: string
  label: string
  score: number
  star_rating: number  // 0-5 星（半星步进）
  max_score: number
  weight: number
  comment: string
}

export interface SupplierEvaluation {
  supplier_id: string
  supplier_name: string
  total_score: number
  total_star: number  // 0-5 星（半星步进）
  rank: number
  risk_level: string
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
  total_star: number  // 0-5 星（半星步进）
  rank: number
  price_score: number
  price_star: number
  delivery_score: number
  delivery_star: number
  quality_score: number
  quality_star: number
}
