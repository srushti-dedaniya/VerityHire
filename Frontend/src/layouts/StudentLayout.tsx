import {
  Bell,
  BookOpen,
  Bookmark,
  Briefcase,
  Code2,
  Compass,
  FileSearch,
  Gift,
  GitBranch,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  Sparkles,
  Target,
  TrendingUp,
  X,
} from 'lucide-react'
import { useState } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import BrandMark from '@/components/common/BrandMark'
import NotificationBell from '@/components/notifications/NotificationBell'
import { useAuth } from '@/context/AuthContext'
import { cn } from '@/lib/utils'

const studentLinks = [
  { to: '/student/dashboard', label: 'Overview', icon: LayoutDashboard },
  { to: '/student/jobs', label: 'Discover Jobs', icon: Compass },
  { to: '/student/saved-jobs', label: 'Saved Jobs', icon: Bookmark },
  { to: '/student/applications', label: 'My Applications', icon: Briefcase },
  { to: '/student/offers', label: 'My Offers', icon: Gift },
  { to: '/student/resume-analyzer', label: 'Resume Analyzer', icon: FileSearch },
  { to: '/student/history', label: 'Analysis History', icon: BookOpen },
  { to: '/student/skill-gap', label: 'Skill Gap Analysis', icon: TrendingUp },
  { to: '/student/github', label: 'GitHub Evidence', icon: GitBranch },
  { to: '/student/project-verification', label: 'Project & URLs', icon: Target },
  { to: '/student/evidence', label: 'Evidence Vault', icon: Sparkles },
  { to: '/student/roadmap', label: 'Learning Roadmap', icon: BookOpen },
  { to: '/student/coding-assessments', label: 'Coding Assessments', icon: Code2 },
  { to: '/student/interviews', label: 'My Interviews', icon: MessageSquare },
  { to: '/student/notifications', label: 'Notifications', icon: Bell },
]

export default function StudentLayout() {
  const { user, studentProfile, logout } = useAuth()
  const navigate = useNavigate()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
  }

  const initials = (user?.full_name ?? 'S')
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  return (
    <div className="flex min-h-screen bg-ivory text-espresso">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-terracotta focus:px-4 focus:py-2 focus:text-xs focus:font-semibold focus:text-cream"
      >
        Skip to main content
      </a>

      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 flex bg-espresso/40 lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Student navigation menu"
        >
          <aside className="flex w-72 max-w-[82vw] flex-col bg-cream px-5 py-6 shadow-xl">
            <div className="flex items-center justify-between">
              <BrandMark tone="terracotta" />
              <button
                type="button"
                aria-label="Close navigation menu"
                onClick={() => setMobileMenuOpen(false)}
                className="cursor-pointer rounded-full p-2 text-espresso hover:bg-beige/60"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav aria-label="Mobile student navigation" className="mt-6 flex-1 space-y-1 overflow-y-auto">
              {studentLinks.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  onClick={() => setMobileMenuOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      'flex items-center gap-3 rounded-2xl px-3.5 py-2.5 text-sm font-medium transition',
                      isActive
                        ? 'bg-terracotta text-cream shadow-sm'
                        : 'text-muted hover:bg-beige/55 hover:text-espresso',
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

      <aside className="hidden w-72 shrink-0 flex-col border-r border-border bg-cream px-5 py-6 lg:flex">
        <Link to="/student/dashboard" className="px-2">
          <BrandMark tone="terracotta" />
        </Link>
        <p className="mt-2 px-2 font-accent text-lg text-terracotta">Student Studio</p>

        <nav aria-label="Student navigation" className="mt-6 flex-1 space-y-1">
          {studentLinks.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 rounded-2xl px-3.5 py-2.5 text-sm font-medium transition',
                  isActive
                    ? 'bg-terracotta text-cream shadow-sm'
                    : 'text-muted hover:bg-beige/55 hover:text-espresso',
                )
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="mt-6 rounded-2xl border border-border bg-ivory/75 p-3.5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-terracotta/15 text-sm font-bold text-terracotta">
              {initials}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-espresso">{user?.full_name}</p>
              <p className="truncate text-xs text-muted">
                {studentProfile?.university_name ?? user?.email}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="mt-3 flex w-full cursor-pointer items-center justify-center gap-2 rounded-full border border-border bg-cream py-2 text-xs font-semibold text-espresso transition hover:bg-beige/60"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-border/80 bg-cream/95 px-6 py-4 lg:px-10">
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
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-terracotta">
                Student Workspace
              </p>
              <p className="text-sm text-muted">
                {studentProfile?.degree
                  ? `${studentProfile.degree} · Class of ${studentProfile.graduation_year ?? '—'}`
                  : 'Career Readiness Portal'}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <NotificationBell to="/student/notifications" />
            <span className="hidden rounded-full bg-beige/70 px-3 py-1 text-xs font-medium text-espresso sm:inline">
              {user?.email}
            </span>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-border bg-cream px-3.5 py-1.5 text-xs font-semibold text-espresso transition hover:bg-beige/60 lg:hidden"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign Out
            </button>
          </div>
        </header>

        <main id="main-content" className="mx-auto w-full max-w-6xl flex-1 px-6 py-8 lg:px-10">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
