import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios'

// Use relative /api/v1 by default so Vite's dev proxy shares localhost cookie origin.
export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/+$/, '')

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
})

let inMemoryAccessToken: string | null = null
let refreshPromise: Promise<string | null> | null = null
let onAuthFailureHandler: (() => void) | null = null

const SKIP_REFRESH_PATHS = [
  '/auth/login',
  '/auth/refresh',
  '/auth/logout',
  '/auth/register/student',
  '/auth/register/hr',
  '/auth/forgot-password',
  '/auth/reset-password',
]

export function setAccessToken(token: string | null): void {
  inMemoryAccessToken = token
}

export function getAccessToken(): string | null {
  return inMemoryAccessToken
}

export function registerAuthFailureHandler(handler: (() => void) | null): void {
  onAuthFailureHandler = handler
}

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (inMemoryAccessToken && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${inMemoryAccessToken}`
  }
  return config
})

async function requestFreshAccessToken(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = axios
      .post<{ access_token: string }>(
        `${API_BASE_URL}/auth/refresh`,
        {},
        { withCredentials: true, timeout: 10000 },
      )
      .then((res) => {
        const nextToken = res.data.access_token
        inMemoryAccessToken = nextToken
        return nextToken
      })
      .catch(() => {
        inMemoryAccessToken = null
        return null
      })
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

interface RetryableConfig extends InternalAxiosRequestConfig {
  _retry?: boolean
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as RetryableConfig | undefined
    const status = error.response?.status
    const requestUrl = originalRequest?.url ?? ''
    const shouldSkip = SKIP_REFRESH_PATHS.some((path) => requestUrl.includes(path))

    if (status === 401 && originalRequest && !originalRequest._retry && !shouldSkip) {
      originalRequest._retry = true
      const newToken = await requestFreshAccessToken()
      if (newToken) {
        originalRequest.headers.Authorization = `Bearer ${newToken}`
        return apiClient(originalRequest)
      }
      onAuthFailureHandler?.()
    }
    return Promise.reject(error)
  },
)

export function extractApiErrorMessage(error: unknown, fallback = 'Something went wrong.'): string {
  if (axios.isAxiosError(error)) {
    const detail = (error.response?.data as { detail?: unknown } | undefined)?.detail
    if (typeof detail === 'string' && detail.trim()) {
      return detail
    }
    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0] as { msg?: string }
      if (typeof first?.msg === 'string') {
        return first.msg.replace(/^Value error,\s*/i, '')
      }
    }
  }
  return fallback
}

export interface HealthResponse {
  status: string
  service: string
  version: string
  environment: string
  database: {
    type: string
    connected: boolean
    detail: string
  }
}

export async function fetchHealthStatus(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>('/health')
  return data
}
