import { apiClient } from '@/services/api/client'
import type {
  CertificateEvidenceItem,
  GitHubAccountInfo,
  HRCandidateEvidence,
  LearningRoadmapRecord,
  ProjectEvidenceItem,
  SkillGapAnalysisRecord,
  UnifiedEvidenceItem,
  VerifiedRepositoryItem,
} from '@/types/phaseC'

export const phaseCService = {
  // Skill Gap
  async analyzeGaps(payload: { target_role: string; job_description_text?: string; analysis_id?: string }): Promise<SkillGapAnalysisRecord> {
    const { data } = await apiClient.post<SkillGapAnalysisRecord>('/skills/analyze-gaps', payload)
    return data
  },

  async getMySkills(): Promise<{
    skills: Array<{ skill_name: string; proficiency: { level: string; confidence: number; reasoning: string; source_count: number; missing_information: string }; resume_status: string; github_repo_count: number; project_url_count: number; certificate_count: number; related_skills: string[] }>
    latest_gap_analysis: SkillGapAnalysisRecord | null
    disclaimer: string
  }> {
    const { data } = await apiClient.get('/skills/my-skills')
    return data
  },

  async getSkillDetails(skillName: string) {
    const { data } = await apiClient.get(`/skills/${encodeURIComponent(skillName)}/details`)
    return data
  },

  // GitHub
  async getGitHubConnect(): Promise<{ configured: boolean; authorization_url: string | null; message?: string }> {
    const { data } = await apiClient.get('/github/connect')
    return data
  },

  async getGitHubAccount(): Promise<GitHubAccountInfo> {
    const { data } = await apiClient.get<GitHubAccountInfo>('/github/account')
    return data
  },

  async listRepositories(): Promise<VerifiedRepositoryItem[]> {
    const { data } = await apiClient.get<VerifiedRepositoryItem[]>('/github/repositories')
    return data
  },

  async analyzeRepository(repository_url: string, shared_with_hr = false): Promise<VerifiedRepositoryItem> {
    const { data } = await apiClient.post<VerifiedRepositoryItem>('/github/repositories/analyze', {
      repository_url,
      shared_with_hr,
    })
    return data
  },

  async toggleRepoShare(repositoryId: string, shared_with_hr: boolean): Promise<VerifiedRepositoryItem> {
    const { data } = await apiClient.patch<VerifiedRepositoryItem>(`/github/repositories/${repositoryId}/share`, {
      shared_with_hr,
    })
    return data
  },

  async disconnectGitHub(): Promise<void> {
    await apiClient.delete('/github/disconnect')
  },

  // Projects & Certificates & Unified Dashboard
  async verifyProjectURL(payload: { project_url: string; project_title?: string; shared_with_hr?: boolean }): Promise<ProjectEvidenceItem> {
    const { data } = await apiClient.post<ProjectEvidenceItem>('/evidence/project/verify', payload)
    return data
  },

  async listProjects(): Promise<ProjectEvidenceItem[]> {
    const { data } = await apiClient.get<ProjectEvidenceItem[]>('/evidence/projects')
    return data
  },

  async uploadCertificate(formData: FormData): Promise<CertificateEvidenceItem> {
    const { data } = await apiClient.post<CertificateEvidenceItem>('/evidence/certificates/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return data
  },

  async listCertificates(): Promise<CertificateEvidenceItem[]> {
    const { data } = await apiClient.get<CertificateEvidenceItem[]>('/evidence/certificates')
    return data
  },

  async getEvidenceDashboard(): Promise<{ total: number; counts: Record<string, number>; items: UnifiedEvidenceItem[] }> {
    const { data } = await apiClient.get('/evidence/dashboard')
    return data
  },

  // Roadmaps
  async generateRoadmap(payload: { target_role: string; duration_weeks: number; daily_learning_minutes: number; skill_gap_id?: string }): Promise<LearningRoadmapRecord> {
    const { data } = await apiClient.post<LearningRoadmapRecord>('/roadmaps/generate', payload)
    return data
  },

  async listRoadmaps(): Promise<LearningRoadmapRecord[]> {
    const { data } = await apiClient.get<LearningRoadmapRecord[]>('/roadmaps/')
    return data
  },

  async getRoadmap(roadmapId: string): Promise<LearningRoadmapRecord> {
    const { data } = await apiClient.get<LearningRoadmapRecord>(`/roadmaps/${roadmapId}`)
    return data
  },

  async updateTask(
    roadmapId: string,
    taskId: string,
    payload: { status: 'pending' | 'in_progress' | 'completed'; notes?: string },
  ): Promise<LearningRoadmapRecord> {
    const { data } = await apiClient.patch<LearningRoadmapRecord>(`/roadmaps/${roadmapId}/tasks/${taskId}`, payload)
    return data
  },

  async regenerateRoadmap(roadmapId: string): Promise<LearningRoadmapRecord> {
    const { data } = await apiClient.post<LearningRoadmapRecord>(`/roadmaps/${roadmapId}/regenerate`)
    return data
  },

  // HR Consent-Scoped Evidence
  async getHRCandidateEvidence(candidateId: string): Promise<HRCandidateEvidence> {
    const { data } = await apiClient.get<HRCandidateEvidence>(`/hr/candidates/${candidateId}/evidence`)
    return data
  },
}
