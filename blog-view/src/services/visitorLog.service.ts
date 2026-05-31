import { request } from './request'

export interface VisitorLogPayload {
  path: string
  title?: string
}

export async function trackVisitor(payload: VisitorLogPayload): Promise<void> {
  await request({
    method: 'POST',
    url: '/visitor-logs/track',
    data: payload,
  })
}
