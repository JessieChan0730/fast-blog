import { request } from './request'
import type { CategoryItem, CategoryListQuery } from '@/types/category'

export const categoryService = {
  list(params: CategoryListQuery = {}) {
    return request<CategoryItem[]>({ url: '/categories', method: 'GET', params })
  },
}
