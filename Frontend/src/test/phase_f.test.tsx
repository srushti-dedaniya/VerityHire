import type { ReactNode } from 'react'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ErrorBoundary from '@/components/common/ErrorBoundary'
import { AuthProvider } from '@/context/AuthContext'
import AppRoutes from '@/routes/AppRoutes'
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

vi.mock('@/services/phaseEService', () => ({
  phaseEService: {
    getUnreadCount: vi.fn().mockResolvedValue({ unread_count: 1 }),
  },
}))

const mockedAuth = vi.mocked(authService)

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

beforeEach(() => {
  vi.clearAllMocks()
})

describe('Phase F Performance, Accessibility & Error Resilience', () => {
  it('renders lazy-loaded student route with skip link and mobile navigation drawer', async () => {
    mockedAuth.refresh.mockResolvedValue({
      access_token: 'tok',
      token_type: 'bearer',
      expires_in: 900,
      user: studentMe.user,
    })
    mockedAuth.getMe.mockResolvedValue(studentMe)

    render(
      <MemoryRouter initialEntries={['/student/dashboard']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText(/Good to see you, Aarav/i, {}, { timeout: 5000 })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /skip to main content/i })).toHaveAttribute('href', '#main-content')

    await userEvent.click(screen.getByRole('button', { name: /open navigation menu/i }))
    expect(screen.getByRole('dialog', { name: /student navigation menu/i })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /close navigation menu/i }))
    expect(screen.queryByRole('dialog', { name: /student navigation menu/i })).not.toBeInTheDocument()
  })

  it('catches unexpected render errors inside ErrorBoundary', () => {
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {})
    function Boom(): ReactNode {
      throw new Error('Test render boom')
    }
    render(
      <ErrorBoundary>
        <Boom />
      </ErrorBoundary>,
    )
    expect(screen.getByRole('heading', { name: /something went awry/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /reload page/i })).toBeInTheDocument()
    spy.mockRestore()
  })
})
