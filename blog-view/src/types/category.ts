export type CategoryType = 'blog' | 'photo' | string

export interface CategoryItem {
  id: string | number
  type: CategoryType
  name: string
  slug: string
  description?: string | null
  count?: number | null
  [key: string]: unknown
}

export interface CategoryListQuery {
  type?: CategoryType
}
