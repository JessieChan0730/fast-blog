import type { BlogPost, BlogCategory, BlogTag, BlogAuthor } from './blog'

export interface CommentAuthor {
  name: string
  email?: string
  avatar?: string
  website?: string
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

export type { BlogPost, BlogCategory, BlogTag, BlogAuthor }
