import { request } from './request'
import type { PhotoListQuery, PhotoListResponse } from '@/types/photo'

export const photoService = {
  list(params: PhotoListQuery = {}) {
    return request<PhotoListResponse>({
      url: '/photos',
      method: 'GET',
      params,
    })
  },
}
