import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '@/context/AuthContext'
import AppRoutes from '@/routes/AppRoutes'
import { authService } from '@/services/auth/authService'
import { phaseCService } from '@/services/student/phaseCService'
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

vi.mock('@/services/student/phaseCService', () => ({
  phaseCService: {
    analyzeGaps: vi.fn(),
    getMySkills: vi.fn(),
    getSkillDetails: vi.fn(),
    getGitHubConnect: vi.fn(),
    getGitHubAccount: vi.fn(),
    listRepositories: vi.fn(),
    analyzeRepository: vi.fn(),
    toggleRepoShare: vi.fn(),
    disconnectGitHub: vi.fn(),
    verifyProjectURL: vi.fn(),
    listProjects: vi.fn(),
    uploadCertificate: vi.fn(),
    listCertificates: vi.fn(),
    getEvidenceDashboard: vi.fn(),
    generateRoadmap: vi.fn(),
    listRoadmaps: vi.fn(),
    getRoadmap: vi.fn(),
    updateTask: vi.fn(),
    regenerateRoadmap: vi.fn(),
    getHRCandidateEvidence: vi.fn(),
  },
}))

const mockedAuth = vi.mocked(authService)
const mockedC = vi.mocked(phaseCService)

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

describe('Phase C Skill Intelligence, Evidence & Roadmap UI', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockedAuth.refresh.mockResolvedValue({ access_token: 'tok', token_type: 'bearer', expires_in: 900, user: studentMe.user })
    mockedAuth.getMe.mockResolvedValue(studentMe)
  })

  it('renders skill gap dashboard with categorized skill counts', async () => {
    mockedC.getMySkills.mockResolvedValue({
      skills: [],
      disclaimer: 'AI estimate only.',
      latest_gap_analysis: {
        id: 'sg-1',
        target_role: 'Full-Stack Developer',
        required_skills: [
          {
            skill_name: 'React',
            requirement_type: 'mandatory',
            category: 'Demonstrated Skills',
            proficiency: { level: 'Beginner', confidence: 0.55, reasoning: 'Resume project.', source_count: 1, missing_information: 'Add GitHub.' },
            resume_status: 'supported',
            resume_evidence: 'Built React UI.',
            external_verification_status: 'pending_external',
            related_skills_owned: [],
            next_action: 'Add repo.',
            resources: [],
          },
        ],
        demonstrated_skills: [],
        partially_matched_skills: [],
        missing_skills: [],
        additional_skills: [],
        summary_stats: {
          total_required: 1,
          strong_count: 0,
          demonstrated_count: 1,
          mentioned_only_count: 0,
          partial_count: 0,
          missing_mandatory_count: 0,
          missing_preferred_count: 0,
          external_evidence_count: 0,
          additional_count: 0,
        },
        created_at: '2026-12-19T00:00:00Z',
      },
    })

    renderAt('/student/skill-gap')
    expect(await screen.findByText(/Skill Gap Analysis/i)).toBeInTheDocument()
    expect(await screen.findByText(/Demonstrated Skills/i)).toBeInTheDocument()
    expect(screen.getByText('React')).toBeInTheDocument()
  })

  it('renders GitHub connect page and analyzes public repo URL', async () => {
    const user = userEvent.setup()
    mockedC.getGitHubAccount.mockResolvedValue({ connected: false, oauth_configured: false, account: null })
    mockedC.listRepositories.mockResolvedValue([])
    mockedC.analyzeRepository.mockResolvedValue({
      id: 'repo-1',
      repository_name: 'octocat/demo',
      repository_url: 'https://github.com/octocat/demo',
      description: 'Demo repo',
      primary_language: 'TypeScript',
      is_private: false,
      stars_count: 1,
      forks_count: 0,
      topics: [],
      readme_summary: 'React app',
      detected_technologies: ['React', 'TypeScript'],
      verification_status: 'evidence_found',
      shared_with_hr: false,
      last_checked_at: '2026-12-19T00:00:00Z',
    })

    renderAt('/student/github')
    await user.type(await screen.findByLabelText(/GitHub Repository URL/i), 'https://github.com/octocat/demo')
    await user.click(screen.getByRole('button', { name: /Analyze Repo/i }))

    expect(await screen.findByText('octocat/demo')).toBeInTheDocument()
  })

  it('toggles roadmap task completion and displays updated progress', async () => {
    const user = userEvent.setup()
    const baseRoadmap = {
      id: 'rm-1',
      title: 'Full-Stack — 2-Week Roadmap',
      target_role: 'Full-Stack',
      duration_weeks: 2,
      daily_learning_minutes: 60,
      status: 'active',
      created_at: '2026-12-19T00:00:00Z',
      progress: { roadmap_id: 'rm-1', total_tasks: 1, completed_tasks: 0, in_progress_tasks: 0, overall_percent: 0, weeks: [], notes_count: 0 },
      weeks: [
        {
          id: 'w-1',
          week_number: 1,
          title: 'Week 1: Docker',
          description: null,
          completion_status: 'pending',
          tasks: [
            {
              id: 't-1',
              skill_name: 'Docker',
              title: 'Review core concepts of Docker',
              description: 'Read Docker docs.',
              task_type: 'learn',
              resource_links: [],
              estimated_duration_minutes: 60,
              status: 'pending' as const,
              completed_at: null,
              notes: null,
            },
          ],
        },
      ],
    }
    mockedC.getRoadmap.mockResolvedValue(baseRoadmap)
    mockedC.updateTask.mockResolvedValue({
      ...baseRoadmap,
      progress: { ...baseRoadmap.progress, completed_tasks: 1, overall_percent: 100 },
    })

    renderAt('/student/roadmaps/rm-1')
    await user.click(await screen.findByText(/Review core concepts of Docker/i))
    await waitFor(() => {
      expect(mockedC.updateTask).toHaveBeenCalledWith('rm-1', 't-1', { status: 'completed' })
      expect(screen.getByText('100%')).toBeInTheDocument()
    })
  })
})
