import axios, {
  type AxiosInstance,
  type AxiosRequestConfig,
  type AxiosResponse,
  AxiosError,
} from 'axios'

import { currentLocale } from '@/locales'
import type { ApiErrorResponse, ApiResponse } from '@/types/api'

const baseURL = import.meta.env.VITE_API_BASE_URL || '/api/v1'

const instance: AxiosInstance = axios.create({
  baseURL,
  timeout: 15_000,
  withCredentials: false,
})

// --- Request interceptor ---
instance.interceptors.request.use(
  (config) => {
    config.headers = config.headers ?? {}
    config.headers['Accept-Language'] = currentLocale.value
    return config
  },
  (error) => Promise.reject(error),
)

// --- Response interceptor ---
instance.interceptors.response.use(
  (response: AxiosResponse<ApiResponse>) => response,
  (error: AxiosError<ApiErrorResponse>) => {
    const message =
      error.response?.data?.err ||
      error.response?.data?.msg ||
      error.response?.data?.message ||
      error.message ||
      'Network error'
    // Centralized error reporting hook (toast / logger) goes here.
    console.error('[request]', message)
    return Promise.reject(new Error(message))
  },
)

/**
 * Thin wrapper that unwraps the standard `{ code, msg, data }` envelope.
 * Throws when the API code is not successful.
 */
export async function request<T>(config: AxiosRequestConfig): Promise<T> {
  const res = await instance.request<ApiResponse<T>>(config)
  const body = res.data
  if (body && typeof body === 'object' && 'code' in body) {
    if (body.code !== 200 && body.code !== 0) {
      throw new Error(body.msg || body.message || 'API error')
    }
    return body.data
  }
  // If backend doesn't follow the envelope, return raw payload as-is.
  return res.data as unknown as T
}

export default instance
