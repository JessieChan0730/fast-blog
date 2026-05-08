import { request } from './request'
import type { BlogSearchResult } from '@/types/blog'

export interface SearchResult {
  posts: BlogSearchResult[]
  total: number
}

export const searchService = {
  async search(keyword: string) {
    const posts = await request<BlogSearchResult[]>({
      url: '/blogs/search',
      method: 'GET',
      params: { q: keyword },
    })
    return { posts, total: posts.length }
  },
}
