import { apiClient, setAccessToken } from '@/services/api/client'
import type {
  AuthTokenResponse,
  HRRegisterPayload,
  LoginPayload,
  MeResponse,
  StudentRegisterPayload,
} from '@/types/auth'

export const authService = {
  async login(payload: LoginPayload): Promise<AuthTokenResponse> {
    const { data } = await apiClient.post<AuthTokenResponse>('/auth/login', payload)
    setAccessToken(data.access_token)
    return data
  },

  async registerStudent(payload: StudentRegisterPayload): Promise<AuthTokenResponse> {
    const { data } = await apiClient.post<AuthTokenResponse>('/auth/register/student', payload)
    setAccessToken(data.access_token)
    return data
  },

  async registerHR(payload: HRRegisterPayload): Promise<AuthTokenResponse> {
    const { data } = await apiClient.post<AuthTokenResponse>('/auth/register/hr', payload)
    setAccessToken(data.access_token)
    return data
  },

  async refresh(): Promise<AuthTokenResponse> {
    const { data } = await apiClient.post<AuthTokenResponse>('/auth/refresh', {})
    setAccessToken(data.access_token)
    return data
  },

  async logout(): Promise<void> {
    try {
      await apiClient.post('/auth/logout', {})
    } finally {
      setAccessToken(null)
    }
  },

  async getMe(): Promise<MeResponse> {
    const { data } = await apiClient.get<MeResponse>('/auth/me')
    return data
  },

  async forgotPassword(email: string): Promise<{ message: string }> {
    const { data } = await apiClient.post<{ message: string }>('/auth/forgot-password', { email })
    return data
  },

  async resetPassword(payload: {
    token: string
    new_password: string
    confirm_password: string
  }): Promise<{ message: string }> {
    const { data } = await apiClient.post<{ message: string }>('/auth/reset-password', payload)
    return data
  },
}
