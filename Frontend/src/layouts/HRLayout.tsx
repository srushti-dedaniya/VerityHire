import {
  BarChart3,
  Bell,
  Briefcase,
  Building2,
  CalendarClock,
  ClipboardCheck,
  FileStack,
  Gift,
  GitCompare,
  LayoutDashboard,
  LogOut,
  Menu,
  PlusSquare,
  ShieldCheck,
  Sparkles,
  Users,
  Video,
  X,
} from 'lucide-react'
import { useState } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import BrandMark from '@/components/common/BrandMark'
import NotificationBell from '@/components/notifications/NotificationBell'
import { useAuth } from '@/context/AuthContext'
import { cn } from '@/lib/utils'

const hrLinks = [
  { to: '/hr/dashboard', label: 'Overview', icon: LayoutDashboard },
  { to: '/hr/company-profile', label: 'Company Profile', icon: Building2 },
  { to: '/hr/jobs', label: 'Posted Jobs', icon: Briefcase },
  { to: '/hr/ai-job-assistant', label: 'AI Job Assistant', icon: Sparkles },
  { to: '/hr/create-job', label: 'Create Job', icon: PlusSquare },
  { to: '/hr/batch-upload', label: 'Batch Screening', icon: FileStack },
  { to: '/hr/candidate-ranking', label: 'Candidate Ranking', icon: Users },
  { to: '/hr/candidate-comparison', label: 'Comparison', icon: GitCompare },
  { to: '/hr/evidence-reports', label: 'Evidence Reports', icon: ShieldCheck },
  { to: '/hr/interviews', label: 'Scheduling', icon: CalendarClock },
  { to: '/hr/assessment-builder', label: 'Assessments', icon: ClipboardCheck },
  { to: '/hr/interview-room', label: 'Interview Room', icon: Video },
  { to: '/hr/offers', label: 'Offers', icon: Gift },
  { to: '/hr/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/hr/notifications', label: 'Notifications', icon: Bell },
]

export default function HRLayout() {
  const { user, recruiterProfile, logout } = useAuth()
  const navigate = useNavigate()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="flex min-h-screen bg-ivory text-espresso">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-teal focus:px-4 focus:py-2 focus:text-xs focus:font-semibold focus:text-cream"
      >
        Skip to main content
      </a>

      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 flex bg-espresso/40 lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="HR navigation menu"
        >
          <aside className="flex w-72 max-w-[82vw] flex-col bg-teal px-3 py-6 text-cream shadow-xl">
            <div className="flex items-center justify-between px-2">
              <BrandMark tone="cream" />
              <button
                type="button"
                aria-label="Close navigation menu"
                onClick={() => setMobileMenuOpen(false)}
                className="cursor-pointer rounded-full p-2 text-cream hover:bg-teal-dark"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav aria-label="Mobile HR navigation" className="mt-6 flex-1 space-y-0.5 overflow-y-auto">
              {hrLinks.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  onClick={() => setMobileMenuOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      'flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition',
                      isActive
                        ? 'bg-cream text-teal shadow-sm'
                        : 'text-cream/80 hover:bg-teal-dark hover:text-cream',
                    )
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
          </aside>
          <div className="flex-1" onClick={() => setMobileMenuOpen(false)} />
        </div>
      )}

      <aside className="hidden w-68 shrink-0 flex-col border-r border-teal/15 bg-teal text-cream lg:flex">
        <div className="px-5 py-6">
          <Link to="/hr/dashboard">
            <BrandMark tone="cream" />
          </Link>
          <p className="mt-2 text-[11px] font-semibold uppercase tracking-[0.2em] text-beige/85">
            Recruitment Command
          </p>
        </div>

        <nav aria-label="HR navigation" className="flex-1 space-y-0.5 px-3">
          {hrLinks.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition',
                  isActive
                    ? 'bg-cream text-teal shadow-sm'
                    : 'text-cream/80 hover:bg-teal-dark hover:text-cream',
                )
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="m-3 rounded-2xl border border-cream/15 bg-teal-dark p-3.5">
          <p className="truncate text-sm font-semibold text-cream">{user?.full_name}</p>
          <p className="truncate text-xs text-beige/80">
            {recruiterProfile?.designation ?? 'Recruiter'} ·{' '}
            {recruiterProfile?.company_name ?? 'Organization'}
          </p>
          <button
            type="button"
            onClick={handleLogout}
            className="mt-3 flex w-full cursor-pointer items-center justify-center gap-2 rounded-full border border-cream/25 bg-cream/10 py-2 text-xs font-semibold text-cream transition hover:bg-cream/20"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-border bg-cream px-6 py-4 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              aria-label="Open navigation menu"
              onClick={() => setMobileMenuOpen(true)}
              className="inline-flex cursor-pointer items-center justify-center rounded-full border border-border bg-ivory p-2 text-espresso lg:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-teal">
                HR &amp; Recruitment Portal
              </p>
              <p className="text-sm font-medium text-espresso">
                {recruiterProfile?.company_name ?? 'Organization Workspace'}
                {recruiterProfile?.industry ? ` · ${recruiterProfile.industry}` : ''}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <NotificationBell to="/hr/notifications" />
            <span className="hidden rounded-full border border-teal/20 bg-teal/5 px-3 py-1 text-xs font-semibold text-teal sm:inline">
              {recruiterProfile?.designation ?? 'Recruiter'}
            </span>
            <span className="hidden text-xs text-muted md:inline">{user?.email}</span>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-border bg-cream px-3.5 py-1.5 text-xs font-semibold text-espresso lg:hidden"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign Out
            </button>
          </div>
        </header>

        <main id="main-content" className="mx-auto w-full max-w-7xl flex-1 px-6 py-7 lg:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
