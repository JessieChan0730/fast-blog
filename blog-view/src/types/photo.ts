import type { LoadMorePaginatedData } from './api'

export interface PhotoItem {
  id: string | number
  src: string
  thumb?: string | null
  images?: PhotoImageItem[]
  width?: number | null
  height?: number | null
  title?: string | null
  description?: string | null
  takenAt?: string | null
  location?: string | null
  tags?: string[]
}

export interface PhotoImageItem {
  src: string
  thumb?: string | null
  width?: number | null
  height?: number | null
}

export interface PhotoListQuery {
  page?: number
  pageSize?: number
  categoryId?: string | number | null
}

export interface PhotoApiItem extends PhotoItem {
  [key: string]: unknown
}

export type PhotoListResponse = LoadMorePaginatedData<PhotoApiItem>
