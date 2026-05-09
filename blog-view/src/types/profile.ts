export interface ProfileContact {
  id: number
  platformKey: string
  label?: string | null
  icon?: string | null
  url: string
  sort: number
}

export interface ProfileTag {
  id: number
  name: string
  slug: string
  color?: string | null
  sort: number
}

export interface ProfileRead {
  id: number
  nickname: string
  avatar?: string | null
  signature?: string | null
  bio?: string | null
  location?: string | null
  mbti?: string | null
  job?: string | null
  contacts: ProfileContact[]
  tags: ProfileTag[]
}
