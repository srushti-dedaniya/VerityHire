import { Link, Outlet } from 'react-router-dom'
import BrandMark from '@/components/common/BrandMark'
import { useAuth } from '@/context/AuthContext'

export default function PublicLayout() {
  const { isAuthenticated, user, getDashboardPath } = useAuth()

  return (
    <div className="editorial-grain flex min-h-screen flex-col bg-ivory text-espresso">
      <header className="border-b border-border/80 bg-cream/95">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link to="/">
            <BrandMark showSubtitle />
          </Link>
          <nav aria-label="Primary navigation" className="flex items-center gap-6 text-sm font-medium text-muted">
            <Link to="/features" className="hidden transition hover:text-espresso sm:inline">
              Features
            </Link>
            <Link to="/about" className="hidden transition hover:text-espresso sm:inline">
              About
            </Link>
            <Link to="/contact" className="hidden transition hover:text-espresso sm:inline">
              Contact
            </Link>
            {isAuthenticated && user ? (
              <Link
                to={getDashboardPath(user.role)}
                className="rounded-full bg-teal px-5 py-2 text-cream transition hover:bg-teal-dark"
              >
                Open Dashboard
              </Link>
            ) : (
              <div className="flex items-center gap-3">
                <Link to="/login" className="transition hover:text-espresso">
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="rounded-full bg-terracotta px-5 py-2 text-cream transition hover:bg-terracotta-dark"
                >
                  Get Started
                </Link>
              </div>
            )}
          </nav>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-12">
        <Outlet />
      </main>

      <footer className="mt-16 border-t border-border/80 bg-cream/90">
        <div className="mx-auto flex max-w-6xl flex-col gap-6 px-6 py-10 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <BrandMark showSubtitle />
            <p className="mt-2 max-w-sm text-xs leading-relaxed text-muted">
              Evidence-first career readiness and recruitment intelligence uniting students and
              thoughtful hiring teams.
            </p>
          </div>
          <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm font-medium text-muted">
            <Link to="/features" className="transition hover:text-espresso">
              Features
            </Link>
            <Link to="/about" className="transition hover:text-espresso">
              About
            </Link>
            <Link to="/contact" className="transition hover:text-espresso">
              Contact
            </Link>
            <Link to="/register/student" className="transition hover:text-terracotta">
              For Students
            </Link>
            <Link to="/register/hr" className="transition hover:text-teal">
              For HR Teams
            </Link>
          </div>
        </div>
        <div className="border-t border-border/60 py-4 text-center text-xs text-muted">
          © {new Date().getFullYear()} VerityHire. All rights reserved.
        </div>
      </footer>
    </div>
  )
}
