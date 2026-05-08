import { request } from './request'
import type { PaginatedData } from '@/types/api'
import type { Comment, CommentCreatePayload } from '@/types/comment'

export interface CommentListQuery {
  page?: number
  pageSize?: number
}

export const commentService = {
  list(postId: string | number, params: CommentListQuery = {}) {
    return request<PaginatedData<Comment>>({
      url: `/blogs/${postId}/comments`,
      method: 'GET',
      params,
    })
  },
  create(postId: string | number, payload: CommentCreatePayload) {
    return request<Comment>({
      url: `/blogs/${postId}/comments`,
      method: 'POST',
      data: payload,
    })
  },
}
