import { request } from './request'
import type { PhotoListQuery, PhotoListResponse } from '@/types/photo'
import { resolveAssetUrl } from '@/utils/asset'

export const photoService = {
  async list(params: PhotoListQuery = {}) {
    const data = await request<PhotoListResponse>({
      url: '/photos',
      method: 'GET',
      params,
    })
    return {
      ...data,
      list: data.list.map((photo) => ({
        ...photo,
        src: resolveAssetUrl(photo.src) ?? photo.src,
        thumb: resolveAssetUrl(photo.thumb) ?? photo.thumb,
      })),
    }
  },
}
