import { request } from './request'
import type { Comment } from '@/types/comment'

export interface CommentCreatePayload {
  postId: string | number
  parentId?: string | number | null
  authorName: string
  authorEmail?: string
  authorWebsite?: string
  content: string
}

export const commentService = {
  list(postId: string | number) {
    return request<Comment[]>({
      url: `/blogs/${postId}/comments`,
      method: 'GET',
    })
  },
  create(payload: CommentCreatePayload) {
    return request<Comment>({
      url: `/blogs/${payload.postId}/comments`,
      method: 'POST',
      data: payload,
    })
  },
}
