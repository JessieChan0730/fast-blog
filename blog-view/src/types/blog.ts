export interface BlogCategory {
  id: string | number
  type?: string
  name: string
  slug?: string
  description?: string | null
  count?: number | null
}

export interface BlogTag {
  id: string | number
  name: string
  slug?: string
  count?: number | null
}

export interface BlogAuthor {
  id: string | number
  name: string
  avatar?: string | null
  bio?: string | null
}

export interface BlogPost {
  id: string | number
  title: string
  slug?: string
  excerpt?: string | null
  cover?: string | null
  content?: string | null
  author?: BlogAuthor | null
  category?: BlogCategory | null
  tags?: BlogTag[]
  publishedAt?: string | null
  updatedAt?: string | null
  views?: number
  likes?: number
  comments?: number
  readingMinutes?: number
}

export interface RelatedBlogDto {
  blog_id: number
  title: string
}

export interface BlogSearchResult {
  id: number
  title: string
  excerpt?: string | null
}
