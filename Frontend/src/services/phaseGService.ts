import { apiClient } from '@/services/api/client'

export interface PlatformRecommendation {
  slug: string
  name: string
  relevance_score: number
  rationale: string
  scoring_factors: Record<string, number>
  target_audience: string
  suitable_job_types: string[]
  publishing_method: string
  supports_oauth: boolean
  supports_direct_api: boolean
  supports_updates: boolean
  supports_close: boolean
  official_posting_url: string
  api_eligibility_note: string
}

export interface ExternalPostingItem {
  id: string
  job_id: string
  platform_slug: string
  platform_name: string
  official_posting_url: string | null
  publishing_method: string
  supports_direct_api: boolean
  supports_updates: boolean
  supports_close: boolean
  status: string
  formatted_title: string
  formatted_description: string
  external_posting_id: string | null
  external_posting_url: string | null
  error_detail: string | null
  published_at: string | null
  last_synced_at: string | null
  updated_at: string
}

export const phaseGService = {
  async generateJD(payload: { prompt_text: string; company_name?: string; overrides?: Record<string, unknown> }) {
    const { data } = await apiClient.post('/hr/ai/jobs/generate', payload)
    return data
  },
  async improveJD(structured_jd: Record<string, unknown>, action: string) {
    const { data } = await apiClient.post('/hr/ai/jobs/improve', { structured_jd, action })
    return data
  },
  async suggestTitles(title: string, skills: string[], employment_type: string) {
    const { data } = await apiClient.post('/hr/ai/jobs/suggest-titles', { title, skills, employment_type })
    return data
  },
  async generateScreeningQuestions(title: string, mandatory_skills: string[], employment_type: string) {
    const { data } = await apiClient.post('/hr/ai/jobs/screening-questions', {
      title,
      mandatory_skills,
      employment_type,
    })
    return data
  },
  async recommendPlatforms(payload: {
    title: string
    employment_type: string
    experience_level: string
    skills: string[]
    work_mode: string
    location: string
    job_id?: string
  }): Promise<{ recommendations: PlatformRecommendation[] }> {
    const { data } = await apiClient.post('/hr/ai/jobs/recommend-platforms', payload)
    return data
  },
  async listPlatforms() {
    const { data } = await apiClient.get('/hr/platforms/')
    return data
  },
  async listConnections() {
    const { data } = await apiClient.get('/hr/platforms/connections')
    return data
  },
  async previewDistribution(jobId: string, platforms: string[]) {
    const { data } = await apiClient.post(`/hr/jobs/${jobId}/distribution/preview`, { platforms })
    return data
  },
  async publishDistribution(
    jobId: string,
    payload: {
      platforms: string[]
      confirmed_by_hr: boolean
      formatted_overrides?: Record<string, { title?: string; description?: string }>
    },
  ): Promise<{ job_id: string; postings: ExternalPostingItem[] }> {
    const { data } = await apiClient.post(`/hr/jobs/${jobId}/distribution/publish`, payload)
    return data
  },
  async getJobDistribution(jobId: string): Promise<ExternalPostingItem[]> {
    const { data } = await apiClient.get(`/hr/jobs/${jobId}/distribution`)
    return data
  },
  async manualConfirmPosting(
    jobId: string,
    postingId: string,
    payload: { external_posting_url?: string; external_posting_id?: string; note?: string },
  ): Promise<ExternalPostingItem> {
    const { data } = await apiClient.post(
      `/hr/jobs/${jobId}/distribution/${postingId}/manual-confirm`,
      payload,
    )
    return data
  },
  async retryPosting(jobId: string, postingId: string): Promise<ExternalPostingItem> {
    const { data } = await apiClient.post(`/hr/jobs/${jobId}/distribution/${postingId}/retry`)
    return data
  },
  async closePosting(jobId: string, postingId: string): Promise<ExternalPostingItem> {
    const { data } = await apiClient.post(`/hr/jobs/${jobId}/distribution/${postingId}/close`)
    return data
  },
}
