import { request } from './request'
import type { FriendLink, FriendLinkApplyForm } from '@/types/friendLink'

export const friendLinkService = {
  list() {
    return request<FriendLink[]>({ url: '/friend-links', method: 'GET' })
  },
  apply(form: FriendLinkApplyForm) {
    return request<{ id: string | number }>({
      url: '/friend-links/apply',
      method: 'POST',
      data: form,
    })
  },
}
