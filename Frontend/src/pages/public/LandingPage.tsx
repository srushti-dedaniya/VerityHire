import { useEffect, useState } from 'react'
import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { fetchHealthStatus, type HealthResponse } from '@/services/api/client'

export default function LandingPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    fetchHealthStatus()
      .then((data) => {
        if (active) {
          setHealth(data)
          setError(null)
        }
      })
      .catch(() => {
        if (active) {
          setHealth(null)
          setError('Backend API is not reachable. Start FastAPI on port 8000 to verify connectivity.')
        }
      })
    return () => {
      active = false
    }
  }, [])

  return (
    <div className="animate-fade-in space-y-10">
      <section className="editorial-panel relative overflow-hidden rounded-[2.25rem] p-10 sm:p-14">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-16 -top-16 h-64 w-64 rounded-[55%_45%_42%_58%/48%_56%_44%_52%] bg-beige/80"
        />
        <div className="relative max-w-2xl">
          <p className="font-accent text-2xl text-terracotta">Career readiness, verified.</p>
          <h1 className="mt-2 font-display text-5xl font-semibold leading-tight tracking-tight text-espresso sm:text-6xl">
            VerityHire
          </h1>
          <p className="mt-4 text-base leading-relaxed text-muted sm:text-lg">
            An editorial, evidence-first platform uniting Student career readiness and HR
            recruitment intelligence on one secure foundation.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link
              to="/register"
              className="inline-flex items-center gap-2 rounded-full bg-terracotta px-6 py-3 text-sm font-semibold text-cream transition hover:bg-terracotta-dark"
            >
              Get Started
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/login"
              className="rounded-full border border-border bg-cream px-6 py-3 text-sm font-semibold text-espresso transition hover:bg-beige/60"
            >
              Sign In
            </Link>
          </div>
        </div>
      </section>

      <section className="editorial-card rounded-3xl p-6">
        <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-muted">
          System Connectivity Status
        </h2>
        {health ? (
          <div className="mt-4 grid gap-4 sm:grid-cols-3">
            <div>
              <p className="text-xs text-muted">Backend API</p>
              <p className="mt-1 text-sm font-semibold text-teal">
                {health.status.toUpperCase()} (v{health.version})
              </p>
            </div>
            <div>
              <p className="text-xs text-muted">Selected Database</p>
              <p className="mt-1 text-sm font-semibold text-espresso">{health.database.type}</p>
            </div>
            <div>
              <p className="text-xs text-muted">Database Status</p>
              <p
                className={`mt-1 text-sm font-semibold ${
                  health.database.connected ? 'text-teal' : 'text-danger'
                }`}
              >
                {health.database.connected ? 'Connected' : 'Disconnected'}
              </p>
            </div>
          </div>
        ) : error ? (
          <p className="mt-3 text-sm text-warning">{error}</p>
        ) : (
          <p className="mt-3 text-sm text-muted">Checking backend API health…</p>
        )}
      </section>
    </div>
  )
}
