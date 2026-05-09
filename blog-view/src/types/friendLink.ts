export interface FriendLink {
  id: string | number
  name: string
  url: string
  avatar?: string | null
  description?: string | null
}

export interface FriendLinkApiItem extends FriendLink {
  approved: boolean
  createdAt: string
}

export interface FriendLinkApplyRequest {
  name: string
  url: string
  avatar?: string
  description?: string
  email?: string
}

export type FriendLinkApplyForm = FriendLinkApplyRequest

export interface FriendLinkApplyResponse {
  id: string | number
}
