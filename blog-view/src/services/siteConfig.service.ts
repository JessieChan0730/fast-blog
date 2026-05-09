import { request } from './request'
import type { PublicSiteConfigRead, PublicSiteConfigRequest } from '@/types/siteConfig'

export const siteConfigService = {
  getPublic(params: PublicSiteConfigRequest = {}) {
    return request<PublicSiteConfigRead>({
      url: '/site-config/public',
      method: 'GET',
      params,
    })
  },
}
