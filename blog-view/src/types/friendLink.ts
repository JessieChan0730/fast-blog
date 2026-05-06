export interface FriendLink {
  id: string | number
  name: string
  url: string
  avatar?: string
  description?: string
  approved?: boolean
  createdAt?: string
}

export interface FriendLinkApplyForm {
  name: string
  url: string
  avatar?: string
  description?: string
  email?: string
}
