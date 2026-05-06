import { request } from './request'
import type { BlogCategory } from '@/types/blog'

export const categoryService = {
  list() {
    return request<BlogCategory[]>({ url: '/categories', method: 'GET' })
  },
}
