import { apiClient } from '@/services/api/client'
import type {
  AnalysisDetail,
  AnalysisHistoryItem,
  BatchResultsResponse,
  BatchSummary,
  CandidateRow,
  ImprovementSuggestion,
  UploadedResume,
} from '@/types/intelligence'

export const intelligenceService = {
  // Resumes
  async uploadResume(file: File, onProgress?: (pct: number) => void): Promise<UploadedResume> {
    const form = new FormData()
    form.append('file', file)
    const { data } = await apiClient.post<UploadedResume>('/resumes/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) {
          onProgress(Math.round((evt.loaded * 100) / evt.total))
        }
      },
    })
    return data
  },

  async listResumes(): Promise<UploadedResume[]> {
    const { data } = await apiClient.get<UploadedResume[]>('/resumes/')
    return data
  },

  // Job Descriptions
  async parseJDFile(file: File, title?: string): Promise<{ raw_description: string; parsed_requirements: Record<string, unknown> }> {
    const form = new FormData()
    form.append('file', file)
    if (title) form.append('title', title)
    const { data } = await apiClient.post('/jobs/parse-file', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return data
  },

  // Student Analysis
  async runStudentAnalysis(payload: {
    resume_id: string
    job_title?: string
    job_description_text: string
  }): Promise<AnalysisDetail> {
    const { data } = await apiClient.post<AnalysisDetail>('/analysis/student', payload)
    return data
  },

  async getStudentHistory(): Promise<AnalysisHistoryItem[]> {
    const { data } = await apiClient.get<AnalysisHistoryItem[]>('/analysis/student/history')
    return data
  },

  async getAnalysisDetail(analysisId: string): Promise<AnalysisDetail> {
    const { data } = await apiClient.get<AnalysisDetail>(`/analysis/${analysisId}`)
    return data
  },

  async decideSuggestion(
    analysisId: string,
    suggestionId: string,
    decision: 'accepted' | 'rejected' | 'pending',
  ): Promise<{ analysis_id: string; recommendations: ImprovementSuggestion[] }> {
    const { data } = await apiClient.patch(`/analysis/${analysisId}/suggestions/${suggestionId}`, {
      decision,
    })
    return data
  },

  async downloadAnalysisPdf(analysisId: string): Promise<Blob> {
    const { data } = await apiClient.get<Blob>(`/analysis/${analysisId}/report`, {
      responseType: 'blob',
    })
    return data
  },

  // HR Batch Screening
  async listBatches(): Promise<BatchSummary[]> {
    const { data } = await apiClient.get<BatchSummary[]>('/screening/')
    return data
  },

  async createBatch(payload: {
    title: string
    job_title?: string
    company_name?: string
    raw_description: string
  }): Promise<BatchSummary> {
    const { data } = await apiClient.post<BatchSummary>('/screening/create', payload)
    return data
  },

  async uploadBatchResumes(batchId: string, files: File[]): Promise<{
    batch_id: string
    total_resumes: number
    uploaded: Array<{ candidate_id: string; resume_id: string; filename: string; parsing_status: string }>
    rejected: Array<{ filename: string; reason: string }>
  }> {
    const form = new FormData()
    files.forEach((f) => form.append('files', f))
    const { data } = await apiClient.post(`/screening/${batchId}/upload`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return data
  },

  async processBatch(batchId: string, sync = false): Promise<BatchSummary> {
    const { data } = await apiClient.post<BatchSummary>(
      `/screening/${batchId}/process${sync ? '?sync=true' : ''}`,
    )
    return data
  },

  async getBatchStatus(batchId: string): Promise<BatchSummary> {
    const { data } = await apiClient.get<BatchSummary>(`/screening/${batchId}/status`)
    return data
  },

  async getBatchResults(
    batchId: string,
    params?: {
      search?: string
      sort?: 'highest' | 'lowest' | 'skills' | 'experience'
      filter_by?: 'all' | 'strong_skills' | 'missing_mandatory' | 'completed' | 'failed'
      page?: number
      page_size?: number
    },
  ): Promise<BatchResultsResponse> {
    const { data } = await apiClient.get<BatchResultsResponse>(`/screening/${batchId}/results`, {
      params,
    })
    return data
  },

  async getCandidateDetail(batchId: string, candidateId: string): Promise<AnalysisDetail> {
    const { data } = await apiClient.get<AnalysisDetail>(
      `/screening/${batchId}/candidates/${candidateId}`,
    )
    return data
  },

  async compareCandidates(batchId: string, candidateIds: string[]): Promise<{
    batch_id: string
    candidates: CandidateRow[]
    disclaimer: string
  }> {
    const { data } = await apiClient.get(`/screening/${batchId}/compare`, {
      params: { candidate_ids: candidateIds.join(',') },
    })
    return data
  },

  async exportBatchCsv(batchId: string): Promise<Blob> {
    const { data } = await apiClient.get<Blob>(`/screening/${batchId}/export`, {
      responseType: 'blob',
    })
    return data
  },
}

export function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}
