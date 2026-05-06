export interface PhotoItem {
  id: string | number
  src: string
  thumb?: string
  width?: number
  height?: number
  title?: string
  description?: string
  takenAt?: string
  location?: string
  tags?: string[]
}
