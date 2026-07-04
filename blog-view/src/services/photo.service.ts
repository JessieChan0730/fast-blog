import { request } from './request'
import type { PhotoApiItem, PhotoImageItem, PhotoListQuery, PhotoListResponse } from '@/types/photo'
import { resolveAssetUrl } from '@/utils/asset'

function resolvePhotoImages(photo: PhotoApiItem): PhotoImageItem[] {
  const images =
    Array.isArray(photo.images) && photo.images.length > 0
      ? photo.images
      : [{ src: photo.src, thumb: photo.thumb, width: photo.width, height: photo.height }]

  return images.map((image) => ({
    ...image,
    src: resolveAssetUrl(image.src) ?? image.src,
    thumb: resolveAssetUrl(image.thumb) ?? image.thumb,
  }))
}

export const photoService = {
  async list(params: PhotoListQuery = {}) {
    const data = await request<PhotoListResponse>({
      url: '/photos',
      method: 'GET',
      params,
    })
    return {
      ...data,
      list: data.list.map((photo) => {
        const images = resolvePhotoImages(photo)
        const cover = images[0]

        return {
          ...photo,
          src: cover.src,
          thumb: cover.thumb,
          width: cover.width ?? photo.width,
          height: cover.height ?? photo.height,
          images,
        }
      }),
    }
  },
}
