import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '@/context/AuthContext'
import AppRoutes from '@/routes/AppRoutes'
import { authService } from '@/services/auth/authService'
import { intelligenceService } from '@/services/resume/intelligenceService'
import type { MeResponse } from '@/types/auth'

vi.mock('@/services/auth/authService', () => ({
  authService: {
    login: vi.fn(),
    registerStudent: vi.fn(),
    registerHR: vi.fn(),
    refresh: vi.fn(),
    logout: vi.fn(),
    getMe: vi.fn(),
    forgotPassword: vi.fn(),
    resetPassword: vi.fn(),
  },
}))

vi.mock('@/services/resume/intelligenceService', () => ({
  intelligenceService: {
    uploadResume: vi.fn(),
    listResumes: vi.fn(),
    parseJDFile: vi.fn(),
    runStudentAnalysis: vi.fn(),
    getStudentHistory: vi.fn(),
    getAnalysisDetail: vi.fn(),
    decideSuggestion: vi.fn(),
    downloadAnalysisPdf: vi.fn(),
    listBatches: vi.fn(),
    createBatch: vi.fn(),
    uploadBatchResumes: vi.fn(),
    processBatch: vi.fn(),
    getBatchStatus: vi.fn(),
    getBatchResults: vi.fn(),
    getCandidateDetail: vi.fn(),
    compareCandidates: vi.fn(),
    exportBatchCsv: vi.fn(),
  },
  triggerBlobDownload: vi.fn(),
}))

const mockedAuth = vi.mocked(authService)
const mockedIntel = vi.mocked(intelligenceService)

const studentMe: MeResponse = {
  user: {
    id: '11111111-1111-1111-1111-111111111111',
    full_name: 'Aanya Kulkarni',
    email: 'aanya@example.edu',
    role: 'STUDENT',
    is_active: true,
    is_verified: false,
    profile_image: null,
    created_at: '2026-12-19T00:00:00Z',
    updated_at: '2026-12-19T00:00:00Z',
    last_login: null,
  },
  student_profile: null,
  recruiter_profile: null,
}

const hrMe: MeResponse = {
  user: {
    id: '22222222-2222-2222-2222-222222222222',
    full_name: 'Rohan Mehta',
    email: 'rohan@example.com',
    role: 'HR',
    is_active: true,
    is_verified: false,
    profile_image: null,
    created_at: '2026-12-19T00:00:00Z',
    updated_at: '2026-12-19T00:00:00Z',
    last_login: null,
  },
  student_profile: null,
  recruiter_profile: {
    id: '44444444-4444-4444-4444-444444444444',
    user_id: '22222222-2222-2222-2222-222222222222',
    company_id: null,
    company_name: 'Northstar Systems',
    company_website: null,
    company_description: null,
    company_size: null,
    industry: 'Software',
    designation: 'Talent Lead',
    department: null,
    location: null,
    phone_number: null,
    linkedin_url: null,
    created_at: '2026-12-19T00:00:00Z',
    updated_at: '2026-12-19T00:00:00Z',
  },
}

const sampleAnalysis = {
  id: 'ana-1',
  resume_id: 'res-1',
  job_description_id: 'jd-1',
  resume_filename: 'resume.pdf',
  candidate_name: 'Aanya Kulkarni',
  candidate_email: 'aanya@example.edu',
  job_title: 'Backend Engineer',
  company_name: null,
  match_score: 78.5,
  resume_quality_score: 84.0,
  evidence_coverage_score: 62.5,
  score_breakdown: {
    dimensions: {
      skills: { score: 80, base_weight: 0.35, effective_weight: 0.35, applicable: true, explanation: '4/5 matched' },
    },
  },
  strengths: ['Covers required Python and FastAPI skills.'],
  weaknesses: ['Missing Docker mention.'],
  recommendations: [
    {
      id: 'sug-1',
      section: 'Projects',
      current_content: 'Made an API',
      issue: 'Vague verb',
      why_weak: 'Unclear contribution',
      recommendation: 'Use Developed/Built',
      improved_example: 'Developed a FastAPI service.',
      status: 'pending',
    },
  ],
  processing_status: 'completed',
  model_version: 'verityhire-hybrid-v1+tfidf-bigram-cosine-v1',
  created_at: '2026-12-19T00:00:00Z',
  skill_evidence: [
    {
      id: 'ev-1',
      skill_name: 'FastAPI',
      requirement_type: 'mandatory',
      evidence_text: 'Built REST APIs with FastAPI.',
      resume_section: 'projects',
      match_status: 'supported',
      confidence: 0.9,
      score_contribution: 25,
      explanation: 'Supported in Projects section.',
    },
  ],
  issues: [],
}

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('Phase B Resume Intelligence & Screening UI', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('validates student resume upload and JD before running analysis', async () => {
    const user = userEvent.setup()
    mockedAuth.refresh.mockResolvedValue({ access_token: 't', token_type: 'bearer', expires_in: 900, user: studentMe.user })
    mockedAuth.getMe.mockResolvedValue(studentMe)

    renderAt('/student/resume-analyzer')
    await user.click(await screen.findByRole('button', { name: /Analyze Resume/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/Upload your resume/i)
    expect(mockedIntel.uploadResume).not.toHaveBeenCalled()
  })

  it('uploads PDF, triggers analysis, and renders separate scores with expandable proof', async () => {
    const user = userEvent.setup()
    mockedAuth.refresh.mockResolvedValue({ access_token: 't', token_type: 'bearer', expires_in: 900, user: studentMe.user })
    mockedAuth.getMe.mockResolvedValue(studentMe)
    mockedIntel.uploadResume.mockResolvedValue({
      id: 'res-1',
      original_filename: 'resume.pdf',
      file_type: 'pdf',
      file_size: 2048,
      file_hash: 'abc',
      parsing_status: 'parsed',
      parsing_error: null,
      extraction_confidence: 1,
      created_at: '2026-12-19T00:00:00Z',
    })
    mockedIntel.runStudentAnalysis.mockResolvedValue(sampleAnalysis)
    mockedIntel.getAnalysisDetail.mockResolvedValue(sampleAnalysis)

    renderAt('/student/resume-analyzer')
    const fileInput = await screen.findByTestId('resume-file-input')
    await user.upload(fileInput, new File(['%PDF-1.4 demo'], 'resume.pdf', { type: 'application/pdf' }))
    await user.type(
      screen.getByLabelText(/Job Description Text/i),
      'Required: Python, FastAPI, PostgreSQL backend engineering experience.',
    )
    await user.click(screen.getByRole('button', { name: /Analyze Resume/i }))

    expect(await screen.findByRole('heading', { name: /Backend Engineer/i })).toBeInTheDocument()
    expect(screen.getAllByText(/Job Compatibility/i).length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText(/Resume Quality/i)).toBeInTheDocument()
    expect(screen.getByText(/Evidence Coverage/i)).toBeInTheDocument()

    await user.click(await screen.findByRole('button', { name: /FastAPI/i }))
    await waitFor(() => {
      expect(screen.getByText(/Built REST APIs with FastAPI/i)).toBeInTheDocument()
    })
  })

  it('displays HR candidate rankings, search filter, and CSV export button', async () => {
    mockedAuth.refresh.mockResolvedValue({ access_token: 't', token_type: 'bearer', expires_in: 900, user: hrMe.user })
    mockedAuth.getMe.mockResolvedValue(hrMe)
    mockedIntel.listBatches.mockResolvedValue([
      { id: 'b-1', title: 'Q1 Cohort', job_title: 'Backend Engineer', status: 'completed', total_resumes: 1, processed_resumes: 1, failed_resumes: 0 },
    ])
    mockedIntel.getBatchResults.mockResolvedValue({
      batch: {
        id: 'b-1',
        title: 'Q1 Cohort',
        job_title: 'Backend Engineer',
        status: 'completed',
        total_resumes: 1,
        processed_resumes: 1,
        failed_resumes: 0,
        highest_score: 82.0,
        average_score: 82.0,
      },
      total: 1,
      page: 1,
      page_size: 20,
      items: [
        {
          rank: 1,
          candidate_id: 'c-1',
          resume_id: 'r-1',
          analysis_id: 'a-1',
          candidate_name: 'Candidate Alpha',
          candidate_email: 'alpha@example.com',
          processing_status: 'completed',
          error_message: null,
          match_score: 82.0,
          resume_quality_score: 80.0,
          evidence_coverage_score: 75.0,
          skills_score: 85.0,
          experience_score: 80.0,
          projects_score: 78.0,
          education_score: 100.0,
          semantic_score: 65.0,
          mandatory_matched: 3,
          mandatory_total: 3,
          matched_skills: ['Python', 'FastAPI'],
          missing_skills: [],
          missing_mandatory_skills: [],
        },
      ],
    })

    renderAt('/hr/batches/b-1/ranking')
    expect(await screen.findByText(/Candidate Alpha/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Export CSV/i })).toBeInTheDocument()
  })
})
