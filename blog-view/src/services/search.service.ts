import { request } from './request'
import type { BlogPost } from '@/types/blog'

export interface SearchResult {
  posts: BlogPost[]
  total: number
}

export const searchService = {
  search(keyword: string) {
    return request<SearchResult>({
      url: '/search',
      method: 'GET',
      params: { q: keyword },
    })
  },
}
