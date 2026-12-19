import { Link, Outlet } from 'react-router-dom'
import BrandMark from '@/components/common/BrandMark'
import { useAuth } from '@/context/AuthContext'

export default function PublicLayout() {
  const { isAuthenticated, user, getDashboardPath } = useAuth()

  return (
    <div className="editorial-grain min-h-screen bg-ivory text-espresso">
      <header className="border-b border-border/80 bg-cream/95">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link to="/">
            <BrandMark showSubtitle />
          </Link>
          <nav className="flex items-center gap-6 text-sm font-medium text-muted">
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
      <main className="mx-auto max-w-6xl px-6 py-12">
        <Outlet />
      </main>
    </div>
  )
}
