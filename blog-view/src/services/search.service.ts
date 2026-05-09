import { request } from './request'
import type { BlogSearchResult } from '@/types/blog'

export interface SearchResult {
  posts: BlogSearchResult[]
  total: number
}

export const searchService = {
  async search(keyword: string, limit = 10) {
    const posts = await request<BlogSearchResult[]>({
      url: '/blogs/search',
      method: 'GET',
      params: { q: keyword, limit },
    })
    return { posts, total: posts.length }
  },
}
