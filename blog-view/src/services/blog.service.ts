import { request } from './request'
import type { PaginatedData } from '@/types/api'
import type { BlogPost, RelatedBlogDto } from '@/types/blog'

export interface BlogListQuery {
  page?: number
  pageSize?: number
  categoryId?: string | number | null
  tag?: string
  keyword?: string
}

export const blogService = {
  list(params: BlogListQuery = {}) {
    return request<PaginatedData<BlogPost>>({
      url: '/blogs',
      method: 'GET',
      params,
    })
  },
  detail(id: string | number) {
    return request<BlogPost>({ url: `/blogs/${id}`, method: 'GET' })
  },
  related(id: string | number) {
    return request<RelatedBlogDto[]>({ url: `/blogs/${id}/related`, method: 'GET' }).then(
      (items) => items.map((item) => ({ id: item.blog_id, title: item.title })),
    )
  },
}
