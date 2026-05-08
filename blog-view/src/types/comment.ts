import type { BlogPost, BlogCategory, BlogTag, BlogAuthor } from './blog'

export interface CommentAuthor {
  name: string
  avatar?: string | null
}

export interface Comment {
  id: string | number
  postId: string | number
  parentId?: string | number | null
  author: CommentAuthor
  content: string
  createdAt: string
  likes?: number
  children?: Comment[]
}

export interface CommentCreatePayload {
  parentId?: string | number | null
  authorName: string
  authorEmail: string
  avatar?: string | null
  content: string
  subscribeReply?: boolean
}

export type { BlogPost, BlogCategory, BlogTag, BlogAuthor }
