import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '@/context/AuthContext'
import AppRoutes from '@/routes/AppRoutes'
import { authService } from '@/services/auth/authService'
import { phaseEService } from '@/services/phaseEService'
import { phaseGService } from '@/services/phaseGService'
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

vi.mock('@/services/phaseEService', () => ({
  phaseEService: {
    getUnreadCount: vi.fn().mockResolvedValue({ unread_count: 0 }),
    createJob: vi.fn(),
  },
}))

vi.mock('@/services/phaseGService', () => ({
  phaseGService: {
    generateJD: vi.fn(),
    improveJD: vi.fn(),
    suggestTitles: vi.fn(),
    generateScreeningQuestions: vi.fn(),
    recommendPlatforms: vi.fn(),
    listPlatforms: vi.fn(),
    listConnections: vi.fn(),
    previewDistribution: vi.fn(),
    publishDistribution: vi.fn(),
    getJobDistribution: vi.fn(),
    manualConfirmPosting: vi.fn(),
    retryPosting: vi.fn(),
    closePosting: vi.fn(),
  },
}))

const mockedAuth = vi.mocked(authService)
const mockedE = vi.mocked(phaseEService)
const mockedG = vi.mocked(phaseGService)

const hrMe: MeResponse = {
  user: {
    id: '22222222-2222-2222-2222-222222222222',
    full_name: 'Meera HR',
    email: 'meera@example.com',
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
    designation: 'Hiring Lead',
    department: null,
    location: null,
    phone_number: null,
    linkedin_url: null,
    created_at: '2026-12-19T00:00:00Z',
    updated_at: '2026-12-19T00:00:00Z',
  },
}

beforeEach(() => {
  vi.clearAllMocks()
})

describe('Phase G AI Job Assistant & Multi-Platform Publishing UI', () => {
  it('generates structured JD, recommends platforms, saves draft, and initiates publishing', async () => {
    mockedAuth.refresh.mockResolvedValue({
      access_token: 'tok-hr',
      token_type: 'bearer',
      expires_in: 900,
      user: hrMe.user,
    })
    mockedAuth.getMe.mockResolvedValue(hrMe)
    mockedG.generateJD.mockResolvedValue({
      structured_jd: {
        job_title: 'Frontend Developer Intern',
        employment_type: 'internship',
        experience_level: 'entry',
        required_skills: ['React', 'Tailwind CSS'],
        preferred_skills: ['TypeScript'],
        responsibilities: ['Build responsive UI pages'],
        work_mode: 'remote',
        location: '',
      },
      plain_text_description: 'Role: Frontend Developer Intern',
      skill_analysis: {
        mandatory: [{ skill: 'React', reason: 'Explicitly mentioned.' }],
        preferred: [{ skill: 'TypeScript', reason: 'Improves maintainability.' }],
        bonus: [],
      },
      missing_fields: ['compensation'],
      follow_up_questions: ['What monthly stipend would you like listed?'],
      alternative_titles: ['React Developer Intern'],
      screening_questions: [{ category: 'technical', question: 'Describe a React project.', hr_approved: false }],
      honesty_note: 'No details invented.',
    })
    mockedG.recommendPlatforms.mockResolvedValue({
      recommendations: [
        {
          slug: 'verityhire',
          name: 'VerityHire',
          relevance_score: 100,
          rationale: 'Native central workspace.',
          scoring_factors: { employment_type_fit: 1 },
          target_audience: 'Students',
          suitable_job_types: ['internship'],
          publishing_method: 'direct_api',
          supports_oauth: false,
          supports_direct_api: true,
          supports_updates: true,
          supports_close: true,
          official_posting_url: '/student/jobs',
          api_eligibility_note: 'Built-in.',
        },
        {
          slug: 'internshala',
          name: 'Internshala',
          relevance_score: 92,
          rationale: 'Great fit for internships.',
          scoring_factors: { employment_type_fit: 1 },
          target_audience: 'College students',
          suitable_job_types: ['internship'],
          publishing_method: 'manual_assisted',
          supports_oauth: false,
          supports_direct_api: false,
          supports_updates: false,
          supports_close: false,
          official_posting_url: 'https://internshala.com/employer/post_internship',
          api_eligibility_note: 'Manual assisted only.',
        },
      ],
    })
    mockedE.createJob.mockResolvedValue({ id: 'job-g-1', title: 'Frontend Developer Intern' })
    mockedG.publishDistribution.mockResolvedValue({
      job_id: 'job-g-1',
      postings: [
        {
          id: 'ext-1',
          job_id: 'job-g-1',
          platform_slug: 'verityhire',
          platform_name: 'VerityHire',
          official_posting_url: '/student/jobs',
          publishing_method: 'direct_api',
          supports_direct_api: true,
          supports_updates: true,
          supports_close: true,
          status: 'published',
          formatted_title: 'Frontend Developer Intern',
          formatted_description: 'Desc',
          external_posting_id: null,
          external_posting_url: '/student/jobs',
          error_detail: null,
          published_at: '2026-12-19T00:00:00Z',
          last_synced_at: '2026-12-19T00:00:00Z',
          updated_at: '2026-12-19T00:00:00Z',
        },
        {
          id: 'ext-2',
          job_id: 'job-g-1',
          platform_slug: 'internshala',
          platform_name: 'Internshala',
          official_posting_url: 'https://internshala.com/employer/post_internship',
          publishing_method: 'manual_assisted',
          supports_direct_api: false,
          supports_updates: false,
          supports_close: false,
          status: 'manual_publishing_required',
          formatted_title: 'Frontend Developer Intern',
          formatted_description: 'Desc',
          external_posting_id: null,
          external_posting_url: 'https://internshala.com/employer/post_internship',
          error_detail: null,
          published_at: null,
          last_synced_at: '2026-12-19T00:00:00Z',
          updated_at: '2026-12-19T00:00:00Z',
        },
      ],
    })

    render(
      <MemoryRouter initialEntries={['/hr/ai-job-assistant']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByRole('heading', { name: /AI Job Creation Assistant/i }, { timeout: 5000 })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /use frontend intern example/i }))
    await userEvent.click(screen.getByRole('button', { name: /generate job description/i }))

    expect(await screen.findByText(/Missing details needing HR input/i)).toBeInTheDocument()
    expect(screen.getByText('Internshala')).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /save draft & prepare publishing/i }))
    expect(mockedE.createJob).toHaveBeenCalledTimes(1)

    await userEvent.click(screen.getByLabelText(/I have reviewed and approve publishing/i))
    await userEvent.click(screen.getByRole('button', { name: /publish selected/i }))

    expect(await screen.findByText(/Publish Manually on Internshala/i)).toBeInTheDocument()
  })
})
