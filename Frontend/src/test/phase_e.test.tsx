import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '@/context/AuthContext'
import AppRoutes from '@/routes/AppRoutes'
import { authService } from '@/services/auth/authService'
import { phaseEService } from '@/services/phaseEService'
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
    createJob: vi.fn(),
    listHRJobs: vi.fn(),
    updateJob: vi.fn(),
    publishJob: vi.fn(),
    closeJob: vi.fn(),
    pauseJob: vi.fn(),
    archiveJob: vi.fn(),
    duplicateJob: vi.fn(),
    deleteJob: vi.fn(),
    discoverJobs: vi.fn(),
    getJobDetail: vi.fn(),
    saveJob: vi.fn(),
    unsaveJob: vi.fn(),
    listSavedJobs: vi.fn(),
    applyToJob: vi.fn(),
    listStudentApplications: vi.fn(),
    getStudentApplication: vi.fn(),
    withdrawApplication: vi.fn(),
    listJobApplicationsHR: vi.fn(),
    getApplicationHR: vi.fn(),
    changeApplicationStage: vi.fn(),
    addApplicationNote: vi.fn(),
    linkAssessment: vi.fn(),
    linkInterview: vi.fn(),
    listNotifications: vi.fn(),
    getUnreadCount: vi.fn(),
    markRead: vi.fn(),
    markAllRead: vi.fn(),
    deleteNotification: vi.fn(),
    getAnalyticsOverview: vi.fn(),
    getAnalyticsApplications: vi.fn(),
    getAnalyticsPipeline: vi.fn(),
    getAnalyticsConversion: vi.fn(),
    createOffer: vi.fn(),
    listHROffers: vi.fn(),
    listStudentOffers: vi.fn(),
    acceptOffer: vi.fn(),
    declineOffer: vi.fn(),
    withdrawOffer: vi.fn(),
  },
}))

const mockedAuth = vi.mocked(authService)
const mockedE = vi.mocked(phaseEService)

const studentMe: MeResponse = {
  user: {
    id: '11111111-1111-1111-1111-111111111111',
    full_name: 'Aarav Sharma',
    email: 'aarav@example.edu',
    role: 'STUDENT',
    is_active: true,
    is_verified: false,
    profile_image: null,
    created_at: '2026-12-19T00:00:00Z',
    updated_at: '2026-12-19T00:00:00Z',
    last_login: null,
  },
  student_profile: {
    id: '33333333-3333-3333-3333-333333333333',
    user_id: '11111111-1111-1111-1111-111111111111',
    university_name: 'Example University',
    college_name: null,
    degree: 'B.Tech',
    department: 'CS',
    graduation_year: 2027,
    current_year: null,
    semester: null,
    location: null,
    phone_number: null,
    linkedin_url: null,
    github_url: null,
    portfolio_url: null,
    bio: null,
    created_at: '2026-12-19T00:00:00Z',
    updated_at: '2026-12-19T00:00:00Z',
  },
  recruiter_profile: null,
}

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

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  mockedE.getUnreadCount.mockResolvedValue({ unread_count: 2 })
})

describe('Phase E Recruitment Pipeline & Discovery UI', () => {
  it('student discovers jobs, bookmarks, and submits an application', async () => {
    mockedAuth.refresh.mockResolvedValue({ access_token: 'tok', token_type: 'bearer', expires_in: 900, user: studentMe.user })
    mockedAuth.getMe.mockResolvedValue(studentMe)
    mockedE.discoverJobs.mockResolvedValue({
      total: 1,
      page: 1,
      page_size: 12,
      items: [
        {
          id: 'job-1',
          title: 'Junior Full-Stack Engineer',
          company_name: 'Northstar Systems',
          location: 'Remote',
          work_mode: 'remote',
          employment_type: 'full_time',
          required_skills: ['Python', 'React'],
          application_deadline: null,
          is_saved: false,
          has_applied: false,
          description: 'Build reliable apps.',
          match_preview: {
            match_indicator_percent: 80,
            matched_required_skills: ['Python'],
            missing_required_skills: ['React'],
            disclaimer: 'Transparent indicator only.',
          },
        },
      ],
    })
    mockedE.saveJob.mockResolvedValue({ message: 'Job saved.' })
    mockedE.applyToJob.mockResolvedValue({ reference_id: 'VH-APP-1234ABCD' })

    renderAt('/student/jobs')
    expect(await screen.findByRole('heading', { name: 'Discover Jobs' })).toBeInTheDocument()
    expect(screen.getByText('Junior Full-Stack Engineer')).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /save job/i }))
    expect(mockedE.saveJob).toHaveBeenCalledWith('job-1')

    await userEvent.click(screen.getByRole('button', { name: /apply now/i }))
    expect(await screen.findByText(/VH-APP-1234ABCD/i)).toBeInTheDocument()
  })

  it('student views applications timeline and can withdraw', async () => {
    mockedAuth.refresh.mockResolvedValue({ access_token: 'tok', token_type: 'bearer', expires_in: 900, user: studentMe.user })
    mockedAuth.getMe.mockResolvedValue(studentMe)
    mockedE.listStudentApplications.mockResolvedValue([
      {
        id: 'app-1',
        reference_id: 'VH-APP-9999',
        job_title: 'Platform Engineer',
        company_name: 'Northstar Systems',
        status: 'applied',
        applied_at: '2026-12-19T00:00:00Z',
        match_snapshot: { match_score: 76 },
        history: [
          {
            id: 'h-1',
            previous_status: null,
            new_status: 'applied',
            reason: 'Submitted',
            created_at: '2026-12-19T00:00:00Z',
          },
        ],
      },
    ])
    mockedE.withdrawApplication.mockResolvedValue({ status: 'withdrawn' })

    renderAt('/student/applications')
    expect(await screen.findByRole('heading', { name: 'My Applications' })).toBeInTheDocument()
    expect(screen.getByText('VH-APP-9999')).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /withdraw/i }))
    expect(mockedE.withdrawApplication).toHaveBeenCalledWith('app-1')
  })

  it('hr manages posted jobs and opens Kanban pipeline', async () => {
    mockedAuth.refresh.mockResolvedValue({ access_token: 'tok', token_type: 'bearer', expires_in: 900, user: hrMe.user })
    mockedAuth.getMe.mockResolvedValue(hrMe)
    mockedE.listHRJobs.mockResolvedValue([
      {
        id: 'job-1',
        title: 'Backend Developer',
        company_name: 'Northstar Systems',
        department: 'Engineering',
        location: 'Bengaluru',
        work_mode: 'hybrid',
        employment_type: 'full_time',
        status: 'draft',
        application_count: 3,
        openings_count: 2,
        application_deadline: null,
        created_at: '2026-12-19T00:00:00Z',
      },
    ])
    mockedE.publishJob.mockResolvedValue({ status: 'published' })

    renderAt('/hr/jobs')
    expect(await screen.findByRole('heading', { name: 'Posted Jobs' })).toBeInTheDocument()
    expect(screen.getByText('Backend Developer')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /^Publish$/ }))
    expect(mockedE.publishJob).toHaveBeenCalledWith('job-1')
  })

  it('hr views Kanban pipeline and moves candidate stage', async () => {
    mockedAuth.refresh.mockResolvedValue({ access_token: 'tok', token_type: 'bearer', expires_in: 900, user: hrMe.user })
    mockedAuth.getMe.mockResolvedValue(hrMe)
    mockedE.listJobApplicationsHR.mockResolvedValue({
      job: { id: 'job-1', title: 'Backend Developer', company_name: 'Northstar Systems', status: 'published' },
      stages: ['applied', 'under_review', 'shortlisted', 'selected', 'rejected', 'withdrawn'],
      total: 1,
      items: [
        {
          id: 'app-1',
          reference_id: 'VH-APP-1111',
          candidate_name: 'Aarav Sharma',
          candidate_email: 'aarav@example.edu',
          status: 'applied',
          applied_at: '2026-12-19T00:00:00Z',
          assessment_status: null,
          interview_status: null,
          match_snapshot: { match_score: 82, resume_quality_score: 79, evidence_coverage_score: 70 },
        },
      ],
    })
    mockedE.changeApplicationStage.mockResolvedValue({ status: 'shortlisted' })

    renderAt('/hr/jobs/job-1/pipeline')
    expect(await screen.findByRole('heading', { name: 'Backend Developer' })).toBeInTheDocument()
    expect(screen.getByText('Aarav Sharma')).toBeInTheDocument()

    await userEvent.selectOptions(
      screen.getByLabelText(/move aarav sharma to stage/i),
      'shortlisted',
    )
    expect(mockedE.changeApplicationStage).toHaveBeenCalledWith('app-1', 'shortlisted', undefined)
  })

  it('hr analytics renders live database metrics and charts', async () => {
    mockedAuth.refresh.mockResolvedValue({ access_token: 'tok', token_type: 'bearer', expires_in: 900, user: hrMe.user })
    mockedAuth.getMe.mockResolvedValue(hrMe)
    mockedE.listHRJobs.mockResolvedValue([{ id: 'job-1', title: 'Backend Developer' }])
    mockedE.getAnalyticsOverview.mockResolvedValue({
      total_jobs: 2,
      total_active_jobs: 1,
      total_applications: 5,
      applications_this_week: 3,
      under_review: 2,
      shortlisted: 1,
      assessments_pending: 1,
      interviews_scheduled: 1,
      interviews_completed: 0,
      selected: 0,
      rejected: 0,
      withdrawn: 0,
    })
    mockedE.getAnalyticsApplications.mockResolvedValue({
      over_time: [{ date: '2026-12-19', applications: 3 }],
      by_job: [{ job_id: 'job-1', job_title: 'Backend Developer', applications: 5 }],
    })
    mockedE.getAnalyticsPipeline.mockResolvedValue({
      stages: [{ stage: 'applied', count: 5 }],
      avg_hours_in_stage: [],
    })
    mockedE.getAnalyticsConversion.mockResolvedValue({
      funnel: [{ stage: 'Applied', count: 5 }],
      assessment_total: 2,
      assessment_completed: 1,
      assessment_completion_rate: 50,
      interview_total: 1,
      interview_completed: 1,
      interview_completion_rate: 100,
    })

    renderAt('/hr/analytics')
    expect(await screen.findByRole('heading', { name: 'Hiring Analytics' })).toBeInTheDocument()
    expect(screen.getByText('50%')).toBeInTheDocument()
    expect(screen.getByText('100%')).toBeInTheDocument()
  })

  it('prevents student from accessing HR jobs management', async () => {
    mockedAuth.refresh.mockResolvedValue({ access_token: 'tok', token_type: 'bearer', expires_in: 900, user: studentMe.user })
    mockedAuth.getMe.mockResolvedValue(studentMe)

    renderAt('/hr/jobs')
    expect(await screen.findByText(/Student Workspace/i)).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Posted Jobs' })).not.toBeInTheDocument()
  })
})
