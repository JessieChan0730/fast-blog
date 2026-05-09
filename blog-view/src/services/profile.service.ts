import { request } from './request'
import type { ProfileRead } from '@/types/profile'

export const profileService = {
  get() {
    return request<ProfileRead>({
      url: '/profile',
      method: 'GET',
    })
  },
}
