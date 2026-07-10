export interface ApiResponse<T = any> {
  code: number
  message: string
  data: T | null
}

export interface PaginationData<T = any> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}
