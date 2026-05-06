export interface BlogCategory {
  id: string | number
  name: string
  slug?: string
  description?: string
  count?: number
}

export interface BlogTag {
  id: string | number
  name: string
  slug?: string
  count?: number
}

export interface BlogAuthor {
  id: string | number
  name: string
  avatar?: string
  bio?: string
}

export interface BlogPost {
  id: string | number
  title: string
  slug?: string
  excerpt?: string
  cover?: string
  content?: string
  author?: BlogAuthor
  category?: BlogCategory
  tags?: BlogTag[]
  publishedAt?: string
  updatedAt?: string
  views?: number
  likes?: number
  comments?: number
  readingMinutes?: number
}
