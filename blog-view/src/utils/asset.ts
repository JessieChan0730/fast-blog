const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || '/api/v1'

const assetBaseUrl =
  import.meta.env.VITE_STATIC_BASE_URL ||
  (apiBaseUrl.startsWith('http') ? new URL(apiBaseUrl).origin : '')

function isAbsoluteUrl(url: string) {
  return /^[a-z][a-z\d+\-.]*:/i.test(url) || url.startsWith('//')
}

export function resolveAssetUrl(url?: string | null) {
  if (!url) return url
  if (isAbsoluteUrl(url)) return url
  if (!url.startsWith('/')) return url
  return assetBaseUrl ? `${assetBaseUrl.replace(/\/$/, '')}${url}` : url
}
