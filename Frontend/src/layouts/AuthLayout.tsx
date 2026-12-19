import { Link, Outlet } from 'react-router-dom'
import BrandMark from '@/components/common/BrandMark'

export default function AuthLayout() {
  return (
    <div className="editorial-grain relative min-h-screen overflow-x-clip bg-ivory text-espresso">
      {/* Subtle organic editorial backdrop shapes */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed -right-24 -top-24 h-80 w-80 rounded-[48%_52%_62%_38%/45%_42%_58%_55%] bg-beige/75"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none fixed -bottom-28 -left-20 h-96 w-96 rounded-[58%_42%_45%_55%/52%_60%_40%_48%] bg-beige/55"
      />

      <header className="relative z-10 mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
        <Link to="/" className="transition hover:opacity-85">
          <BrandMark showSubtitle />
        </Link>
        <div className="flex items-center gap-4 text-sm">
          <Link to="/features" className="hidden text-muted transition hover:text-espresso sm:inline">
            Explore Platform
          </Link>
          <Link
            to="/login"
            className="rounded-full border border-border bg-cream px-4 py-1.5 font-medium text-espresso transition hover:bg-beige/60"
          >
            Sign In
          </Link>
        </div>
      </header>

      <main className="relative z-10 mx-auto flex max-w-6xl items-center justify-center px-6 pb-16 pt-4">
        <Outlet />
      </main>
    </div>
  )
}
