import { request } from './request'
import type {
  FriendLinkApiItem,
  FriendLinkApplyRequest,
  FriendLinkApplyResponse,
} from '@/types/friendLink'

export const friendLinkService = {
  list() {
    return request<FriendLinkApiItem[]>({ url: '/friend-links', method: 'GET' })
  },
  apply(form: FriendLinkApplyRequest) {
    return request<FriendLinkApplyResponse>({
      url: '/friend-links/apply',
      method: 'POST',
      data: form,
    })
  },
}
