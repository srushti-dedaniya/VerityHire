import { apiClient } from '@/services/api/client'

export const phaseDService = {
  // HR Assessments
  async createAssessment(payload: Record<string, unknown>) {
    const { data } = await apiClient.post('/assessments/', payload)
    return data
  },
  async listAssessments() {
    const { data } = await apiClient.get('/assessments/')
    return data
  },
  async getAssessment(id: string) {
    const { data } = await apiClient.get(`/assessments/${id}`)
    return data
  },
  async suggestQuestions(payload: { required_skills: string[]; difficulty: string; count: number }) {
    const { data } = await apiClient.post('/assessments/generate-questions', payload)
    return data
  },
  async addQuestion(assessmentId: string, payload: Record<string, unknown>) {
    const { data } = await apiClient.post(`/assessments/${assessmentId}/questions`, payload)
    return data
  },
  async publishAssessment(assessmentId: string) {
    const { data } = await apiClient.put(`/assessments/${assessmentId}/publish`)
    return data
  },
  async assignAssessment(assessmentId: string, payload: { student_emails: string[]; deadline?: string }) {
    const { data } = await apiClient.post(`/assessments/${assessmentId}/assign`, payload)
    return data
  },
  async listAssignments(assessmentId: string) {
    const { data } = await apiClient.get(`/assessments/${assessmentId}/assignments`)
    return data
  },

  // Student Assessments & Code Execution
  async listStudentAssessments() {
    const { data } = await apiClient.get('/student/assessments')
    return data
  },
  async getStudentAssessment(assignmentId: string) {
    const { data } = await apiClient.get(`/student/assessments/${assignmentId}`)
    return data
  },
  async startAssessment(assignmentId: string, consent: { monitoring_consent: boolean; camera_consent: boolean; microphone_consent: boolean }) {
    const { data } = await apiClient.post(`/student/assessments/${assignmentId}/start`, consent)
    return data
  },
  async logIntegrityEvent(assignmentId: string, event_type: string, event_metadata: Record<string, unknown> = {}) {
    await apiClient.post(`/student/assessments/${assignmentId}/events`, { event_type, event_metadata })
  },
  async submitAssessment(assignmentId: string) {
    const { data } = await apiClient.post(`/student/assessments/${assignmentId}/submit`)
    return data
  },
  async getCodeProviderStatus() {
    const { data } = await apiClient.get('/code/provider-status')
    return data
  },
  async runCode(payload: { language: string; source_code: string; stdin?: string }) {
    const { data } = await apiClient.post('/code/run', payload)
    return data
  },
  async submitCode(payload: { session_id: string; question_id: string; language: string; source_code: string }) {
    const { data } = await apiClient.post('/code/submit', payload)
    return data
  },

  // Interviews
  async scheduleInterview(payload: Record<string, unknown>) {
    const { data } = await apiClient.post('/interviews/', payload)
    return data
  },
  async listInterviews() {
    const { data } = await apiClient.get('/interviews/')
    return data
  },
  async getInterview(id: string) {
    const { data } = await apiClient.get(`/interviews/${id}`)
    return data
  },
  async acceptInterview(id: string) {
    const { data } = await apiClient.post(`/interviews/${id}/accept`)
    return data
  },
  async cancelInterview(id: string, reason?: string) {
    const { data } = await apiClient.post(`/interviews/${id}/cancel`, { reason })
    return data
  },
  async joinInterview(id: string) {
    const { data } = await apiClient.post(`/interviews/${id}/join`)
    return data
  },
  async submitConsent(id: string, recording_consent: boolean, monitoring_consent = false) {
    const { data } = await apiClient.post(`/interviews/${id}/consent`, { recording_consent, monitoring_consent })
    return data
  },
  async startRecording(id: string) {
    const { data } = await apiClient.post(`/interviews/${id}/recording/start`)
    return data
  },
  async stopRecording(id: string) {
    const { data } = await apiClient.post(`/interviews/${id}/recording/stop`)
    return data
  },
  async saveTranscript(id: string, transcript_text: string) {
    const { data } = await apiClient.post(`/interviews/${id}/transcribe`, { transcript_text })
    return data
  },
  async analyzeInterview(id: string) {
    const { data } = await apiClient.post(`/interviews/${id}/analyze`)
    return data
  },
  async getInterviewAnalysis(id: string) {
    const { data } = await apiClient.get(`/interviews/${id}/analysis`)
    return data
  },
  async saveNotes(id: string, interviewer_notes: string) {
    const { data } = await apiClient.put(`/interviews/${id}/notes`, { interviewer_notes })
    return data
  },
  async getCandidateAssessmentReport(candidateId: string) {
    const { data } = await apiClient.get(`/hr/candidates/${candidateId}/assessment-report`)
    return data
  },
}
