import { StrictMode } from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '@/context/AuthContext'
import AppRoutes from '@/routes/AppRoutes'
import { authService } from '@/services/auth/authService'
import type { MeResponse, User } from '@/types/auth'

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
  },
}))

const mockedAuth = vi.mocked(authService)

const studentUser: User = {
  id: '11111111-1111-1111-1111-111111111111',
  full_name: 'Aanya Kulkarni',
  email: 'aanya@university.edu',
  role: 'STUDENT',
  is_active: true,
  is_verified: false,
  profile_image: null,
  created_at: '2026-12-19T00:00:00Z',
  updated_at: '2026-12-19T00:00:00Z',
  last_login: null,
}

const hrUser: User = {
  id: '22222222-2222-2222-2222-222222222222',
  full_name: 'Rohan Mehta',
  email: 'rohan@northstar.com',
  role: 'HR',
  is_active: true,
  is_verified: false,
  profile_image: null,
  created_at: '2026-12-19T00:00:00Z',
  updated_at: '2026-12-19T00:00:00Z',
  last_login: null,
}

const studentMe: MeResponse = {
  user: studentUser,
  student_profile: {
    id: '33333333-3333-3333-3333-333333333333',
    user_id: studentUser.id,
    university_name: 'Pune Institute of Technology',
    college_name: null,
    degree: 'B.Tech',
    department: 'Computer Science',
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
  user: hrUser,
  student_profile: null,
  recruiter_profile: {
    id: '44444444-4444-4444-4444-444444444444',
    user_id: hrUser.id,
    company_id: '55555555-5555-5555-5555-555555555555',
    company_name: 'Northstar Systems',
    company_website: 'https://northstar.example.com',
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

function renderAt(initialRoute: string) {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('Phase A Authentication & RBAC Flows', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockedAuth.refresh.mockRejectedValue(new Error('No session'))
  })

  it('renders role selection with Student and HR options', async () => {
    renderAt('/register')
    expect(await screen.findByText(/Join as a Student/i)).toBeInTheDocument()
    expect(screen.getByText(/Join as an HR \/ Recruiter/i)).toBeInTheDocument()
  })

  it('validates login form fields before calling API', async () => {
    const user = userEvent.setup()
    renderAt('/login')
    await user.click(await screen.findByRole('button', { name: /Sign In/i }))
    expect(await screen.findByText(/Enter a valid email address/i)).toBeInTheDocument()
    expect(screen.getByText(/Enter your password/i)).toBeInTheDocument()
    expect(mockedAuth.login).not.toHaveBeenCalled()
  })

  it('shows error feedback on failed login', async () => {
    const user = userEvent.setup()
    mockedAuth.login.mockRejectedValue({
      isAxiosError: true,
      response: { data: { detail: 'Invalid email or password.' } },
    })

    renderAt('/login')
    await user.type(await screen.findByLabelText(/Email Address/i), 'bad@example.com')
    await user.type(screen.getByLabelText(/^Password$/i), 'Wrong#123')
    await user.click(screen.getByRole('button', { name: /Sign In/i }))

    expect(await screen.findByRole('alert')).toHaveTextContent(/Invalid email or password/i)
  })

  it('validates student registration password strength and mismatch', async () => {
    const user = userEvent.setup()
    renderAt('/register/student')
    await user.type(await screen.findByLabelText(/Full Name/i), 'Aanya Kulkarni')
    await user.type(screen.getByLabelText(/Email Address/i), 'aanya@university.edu')
    await user.type(screen.getByLabelText(/^Password$/i), 'weak')
    await user.type(screen.getByLabelText(/Confirm Password/i), 'different')
    await user.click(screen.getByRole('button', { name: /Create Student Account/i }))

    expect(await screen.findByText(/Password must be at least 8 characters/i)).toBeInTheDocument()
    expect(screen.getByText(/Passwords do not match/i)).toBeInTheDocument()
    expect(mockedAuth.registerStudent).not.toHaveBeenCalled()
  })

  it('redirects unauthenticated users away from protected routes to login', async () => {
    renderAt('/student/dashboard')
    expect(await screen.findByText(/Sign in to VerityHire/i)).toBeInTheDocument()
  })

  it('logs in student and redirects to student dashboard with real profile info', async () => {
    const user = userEvent.setup()
    mockedAuth.login.mockResolvedValue({
      access_token: 'tok-student',
      token_type: 'bearer',
      expires_in: 900,
      user: studentUser,
    })
    mockedAuth.getMe.mockResolvedValue(studentMe)

    renderAt('/login')
    await user.type(await screen.findByLabelText(/Email Address/i), studentUser.email)
    await user.type(screen.getByLabelText(/^Password$/i), 'Verity#2026')
    await user.click(screen.getByRole('button', { name: /Sign In/i }))

    expect(await screen.findByText(/Good to see you, Aanya/i, {}, { timeout: 5000 })).toBeInTheDocument()
    expect(screen.getAllByText(/Pune Institute of Technology/i).length).toBeGreaterThan(0)
  })

  it('prevents HR user from accessing student route and redirects to HR dashboard', async () => {
    mockedAuth.refresh.mockResolvedValue({
      access_token: 'tok-hr',
      token_type: 'bearer',
      expires_in: 900,
      user: hrUser,
    })
    mockedAuth.getMe.mockResolvedValue(hrMe)

    renderAt('/student/dashboard')
    expect(await screen.findByRole('heading', { name: /Northstar Systems/i })).toBeInTheDocument()
    expect(screen.queryByText(/Good to see you/i)).not.toBeInTheDocument()
  })

  it('logs out authenticated user and redirects back to login', async () => {
    const user = userEvent.setup()
    mockedAuth.refresh.mockResolvedValue({
      access_token: 'tok-student',
      token_type: 'bearer',
      expires_in: 900,
      user: studentUser,
    })
    mockedAuth.getMe.mockResolvedValue(studentMe)
    mockedAuth.logout.mockResolvedValue()

    renderAt('/student/dashboard')
    await screen.findByText(/Good to see you, Aanya/i)

    const signOutButtons = screen.getAllByRole('button', { name: /Sign Out/i })
    await user.click(signOutButtons[0])

    await waitFor(() => {
      expect(mockedAuth.logout).toHaveBeenCalledTimes(1)
      expect(screen.getByText(/Sign in to VerityHire/i)).toBeInTheDocument()
    })
  })

  it('completes session verification under React StrictMode with a single refresh call', async () => {
    mockedAuth.refresh.mockResolvedValue({
      access_token: 'tok-hr',
      token_type: 'bearer',
      expires_in: 900,
      user: hrUser,
    })
    mockedAuth.getMe.mockResolvedValue(hrMe)

    render(
      <StrictMode>
        <MemoryRouter initialEntries={['/hr/dashboard']}>
          <AuthProvider>
            <AppRoutes />
          </AuthProvider>
        </MemoryRouter>
      </StrictMode>,
    )

    expect(await screen.findByRole('heading', { name: /Northstar Systems/i })).toBeInTheDocument()
    expect(mockedAuth.refresh).toHaveBeenCalledTimes(1)
  })
})
