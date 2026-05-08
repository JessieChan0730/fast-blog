import { request } from './request'
import type { BlogCategory } from '@/types/blog'

export interface CategoryListQuery {
  type?: 'blog' | 'photo' | string
}

export const categoryService = {
  list(params: CategoryListQuery = {}) {
    return request<BlogCategory[]>({ url: '/categories', method: 'GET', params })
  },
}
