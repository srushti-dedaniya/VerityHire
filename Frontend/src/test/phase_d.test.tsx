import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '@/context/AuthContext'
import AppRoutes from '@/routes/AppRoutes'
import { phaseDService } from '@/services/assessment/phaseDService'
import { authService } from '@/services/auth/authService'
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

vi.mock('@/services/assessment/phaseDService', () => ({
  phaseDService: {
    createAssessment: vi.fn(),
    listAssessments: vi.fn(),
    getAssessment: vi.fn(),
    suggestQuestions: vi.fn(),
    addQuestion: vi.fn(),
    publishAssessment: vi.fn(),
    assignAssessment: vi.fn(),
    listAssignments: vi.fn(),
    listStudentAssessments: vi.fn(),
    getStudentAssessment: vi.fn(),
    startAssessment: vi.fn(),
    logIntegrityEvent: vi.fn(),
    submitAssessment: vi.fn(),
    getCodeProviderStatus: vi.fn(),
    runCode: vi.fn(),
    submitCode: vi.fn(),
    scheduleInterview: vi.fn(),
    listInterviews: vi.fn(),
    getInterview: vi.fn(),
    acceptInterview: vi.fn(),
    cancelInterview: vi.fn(),
    joinInterview: vi.fn(),
    submitConsent: vi.fn(),
    startRecording: vi.fn(),
    stopRecording: vi.fn(),
    saveTranscript: vi.fn(),
    analyzeInterview: vi.fn(),
    getInterviewAnalysis: vi.fn(),
    saveNotes: vi.fn(),
    getCandidateAssessmentReport: vi.fn(),
  },
}))

const mockedAuth = vi.mocked(authService)
const mockedD = vi.mocked(phaseDService)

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

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('Phase D Assessments & Interviews UI', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('allows HR to create a draft assessment and request AI-suggested questions', async () => {
    const user = userEvent.setup()
    mockedAuth.refresh.mockResolvedValue({ access_token: 'tok', token_type: 'bearer', expires_in: 900, user: hrMe.user })
    mockedAuth.getMe.mockResolvedValue(hrMe)
    mockedD.listAssessments.mockResolvedValue([])
    mockedD.createAssessment.mockResolvedValue({ id: 'a-1', title: 'Round 1', difficulty: 'medium', duration_minutes: 60, status: 'draft', question_count: 0 })
    mockedD.suggestQuestions.mockResolvedValue([
      {
        title: 'Two Sum Indices',
        category: 'Hashing',
        difficulty: 'easy',
        description: 'Return indices of pair summing to target.',
        input_format: '',
        output_format: '',
        constraints: '',
        sample_input: '',
        sample_output: '',
        explanation: '',
        marks: 25,
        test_cases: [],
      },
    ])

    renderAt('/hr/assessment-builder')
    await user.type(await screen.findByLabelText(/Assessment Title/i), 'Round 1')
    await user.click(screen.getByRole('button', { name: /Create Draft/i }))
    expect(await screen.findByText(/Draft assessment "Round 1" created/i)).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: /Recommend Questions/i }))
    expect(await screen.findByText('Two Sum Indices')).toBeInTheDocument()
  })

  it('renders student coding assessments and interview scheduling lists', async () => {
    mockedAuth.refresh.mockResolvedValue({ access_token: 'tok', token_type: 'bearer', expires_in: 900, user: studentMe.user })
    mockedAuth.getMe.mockResolvedValue(studentMe)
    mockedD.listStudentAssessments.mockResolvedValue([
      {
        assignment_id: 'as-1',
        title: 'Backend Screening Test',
        job_role: 'Backend',
        difficulty: 'medium',
        duration_minutes: 60,
        status: 'assigned',
        deadline: null,
        question_count: 2,
      },
    ])

    renderAt('/student/coding-assessments')
    expect(await screen.findByText('Backend Screening Test')).toBeInTheDocument()
  })
})
