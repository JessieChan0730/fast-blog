import { request } from './request'
import type { PaginatedData } from '@/types/api'
import type { PhotoItem } from '@/types/photo'

export const photoService = {
  list(params: { page?: number; pageSize?: number } = {}) {
    return request<PaginatedData<PhotoItem>>({
      url: '/photos',
      method: 'GET',
      params,
    })
  },
}
