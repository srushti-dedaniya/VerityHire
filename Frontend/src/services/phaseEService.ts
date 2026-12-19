import { apiClient } from '@/services/api/client'

export const phaseEService = {
  // HR Jobs
  async createJob(payload: Record<string, unknown>) {
    const { data } = await apiClient.post('/hr/jobs/', payload)
    return data
  },
  async listHRJobs(status?: string) {
    const { data } = await apiClient.get('/hr/jobs/', { params: status ? { status } : undefined })
    return data
  },
  async updateJob(jobId: string, payload: Record<string, unknown>) {
    const { data } = await apiClient.put(`/hr/jobs/${jobId}`, payload)
    return data
  },
  async publishJob(jobId: string) {
    const { data } = await apiClient.post(`/hr/jobs/${jobId}/publish`)
    return data
  },
  async closeJob(jobId: string) {
    const { data } = await apiClient.post(`/hr/jobs/${jobId}/close`)
    return data
  },
  async pauseJob(jobId: string) {
    const { data } = await apiClient.post(`/hr/jobs/${jobId}/pause`)
    return data
  },
  async archiveJob(jobId: string) {
    const { data } = await apiClient.post(`/hr/jobs/${jobId}/archive`)
    return data
  },
  async duplicateJob(jobId: string) {
    const { data } = await apiClient.post(`/hr/jobs/${jobId}/duplicate`)
    return data
  },

  // Student Discovery & Saved Jobs
  async discoverJobs(params?: Record<string, string | number | undefined>) {
    const { data } = await apiClient.get('/job-postings/', { params })
    return data
  },
  async getJobDetail(jobId: string) {
    const { data } = await apiClient.get(`/job-postings/${jobId}`)
    return data
  },
  async saveJob(jobId: string) {
    const { data } = await apiClient.post(`/student/saved-jobs/${jobId}`)
    return data
  },
  async unsaveJob(jobId: string) {
    const { data } = await apiClient.delete(`/student/saved-jobs/${jobId}`)
    return data
  },
  async listSavedJobs() {
    const { data } = await apiClient.get('/student/saved-jobs/')
    return data
  },

  // Applications & Pipeline
  async applyToJob(payload: { job_id: string; resume_id?: string; cover_note?: string }) {
    const { data } = await apiClient.post('/applications/', payload)
    return data
  },
  async listStudentApplications() {
    const { data } = await apiClient.get('/student/applications/')
    return data
  },
  async withdrawApplication(applicationId: string) {
    const { data } = await apiClient.post(`/student/applications/${applicationId}/withdraw`)
    return data
  },
  async listJobApplicationsHR(jobId: string, params?: { stage?: string; search?: string; sort?: string }) {
    const { data } = await apiClient.get(`/hr/jobs/${jobId}/applications`, { params })
    return data
  },
  async getApplicationHR(applicationId: string) {
    const { data } = await apiClient.get(`/hr/applications/${applicationId}`)
    return data
  },
  async changeApplicationStage(applicationId: string, new_status: string, reason?: string) {
    const { data } = await apiClient.post(`/hr/applications/${applicationId}/status`, { new_status, reason })
    return data
  },
  async addApplicationNote(applicationId: string, note_text: string) {
    const { data } = await apiClient.post(`/hr/applications/${applicationId}/notes`, { note_text })
    return data
  },
  async getStudentApplication(applicationId: string) {
    const { data } = await apiClient.get(`/student/applications/${applicationId}`)
    return data
  },
  async linkAssessment(applicationId: string, assignment_id: string) {
    const { data } = await apiClient.post(`/hr/applications/${applicationId}/link-assessment`, { assignment_id })
    return data
  },
  async linkInterview(applicationId: string, interview_id: string) {
    const { data } = await apiClient.post(`/hr/applications/${applicationId}/link-interview`, { interview_id })
    return data
  },
  async deleteJob(jobId: string) {
    const { data } = await apiClient.delete(`/hr/jobs/${jobId}`)
    return data
  },

  // Notifications
  async listNotifications(unread_only = false) {
    const { data } = await apiClient.get('/notifications/', { params: { unread_only } })
    return data
  },
  async getUnreadCount(): Promise<{ unread_count: number }> {
    const { data } = await apiClient.get('/notifications/unread-count')
    return data
  },
  async markRead(notificationId: string) {
    await apiClient.post(`/notifications/${notificationId}/read`)
  },
  async markAllRead() {
    await apiClient.post('/notifications/read-all')
  },
  async deleteNotification(notificationId: string) {
    await apiClient.delete(`/notifications/${notificationId}`)
  },

  // Analytics
  async getAnalyticsOverview(jobId?: string) {
    const { data } = await apiClient.get('/hr/analytics/overview', { params: jobId ? { job_id: jobId } : undefined })
    return data
  },
  async getAnalyticsApplications(jobId?: string, days = 30) {
    const { data } = await apiClient.get('/hr/analytics/applications', { params: { job_id: jobId, days } })
    return data
  },
  async getAnalyticsPipeline(jobId?: string) {
    const { data } = await apiClient.get('/hr/analytics/pipeline', { params: jobId ? { job_id: jobId } : undefined })
    return data
  },
  async getAnalyticsConversion(jobId?: string) {
    const { data } = await apiClient.get('/hr/analytics/conversion', { params: jobId ? { job_id: jobId } : undefined })
    return data
  },

  // Offers
  async createOffer(applicationId: string, payload: Record<string, unknown>) {
    const { data } = await apiClient.post(`/hr/applications/${applicationId}/offers`, payload)
    return data
  },
  async listHROffers() {
    const { data } = await apiClient.get('/hr/offers/')
    return data
  },
  async listStudentOffers() {
    const { data } = await apiClient.get('/student/offers/')
    return data
  },
  async acceptOffer(offerId: string) {
    const { data } = await apiClient.post(`/student/offers/${offerId}/accept`)
    return data
  },
  async declineOffer(offerId: string, reason?: string) {
    const { data } = await apiClient.post(`/student/offers/${offerId}/decline`, { reason })
    return data
  },
  async withdrawOffer(offerId: string) {
    const { data } = await apiClient.post(`/hr/offers/${offerId}/withdraw`)
    return data
  },
}
