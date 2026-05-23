export interface ApiResponse<T = unknown> {
  code: number
  message?: string
  msg?: string
  data: T
}

export interface ApiErrorResponse {
  code?: number
  message?: string
  msg?: string
  err?: string
  detail?: unknown
  data?: unknown
}

export interface PaginatedData<T = unknown> {
  list: T[]
  total: number
  page: number
  pageSize: number
}

export interface LoadMorePaginatedData<T = unknown> extends PaginatedData<T> {
  hasMore: boolean
}
