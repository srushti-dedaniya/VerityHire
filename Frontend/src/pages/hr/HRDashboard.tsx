import { ArrowRight, Building2, CalendarClock, PlusSquare, Users } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '@/context/AuthContext'

export default function HRDashboard() {
  const { user, recruiterProfile } = useAuth()

  return (
    <div className="animate-fade-in space-y-6">
      {/* Structured header strip */}
      <section className="editorial-panel flex flex-col justify-between gap-5 rounded-3xl p-7 md:flex-row md:items-center">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-teal">
            Recruitment Overview
          </p>
          <h1 className="mt-1 font-display text-3xl font-semibold text-espresso">
            {recruiterProfile?.company_name ?? 'Talent Workspace'}
          </h1>
          <p className="mt-1.5 text-sm text-muted">
            Signed in as <span className="font-medium text-espresso">{user?.full_name}</span>
            {recruiterProfile?.designation ? ` · ${recruiterProfile.designation}` : ''}
            {recruiterProfile?.industry ? ` · ${recruiterProfile.industry}` : ''}
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link
            to="/hr/create-job"
            className="inline-flex items-center gap-2 rounded-full bg-teal px-5 py-2.5 text-sm font-semibold text-cream transition hover:bg-teal-dark"
          >
            <PlusSquare className="h-4 w-4" />
            Create Job
          </Link>
          <Link
            to="/hr/company-profile"
            className="inline-flex items-center gap-2 rounded-full border border-border bg-cream px-5 py-2.5 text-sm font-semibold text-espresso transition hover:bg-beige/60"
          >
            Company Profile
          </Link>
        </div>
      </section>

      {/* Structured KPI row */}
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Active Roles', value: '0', hint: 'No published openings yet' },
          { label: 'Candidates Screened', value: '0', hint: 'Batch screening in Phase B' },
          { label: 'Evidence Reports', value: '—', hint: 'Verification engine in Phase C' },
          { label: 'Interviews Scheduled', value: '0', hint: 'Scheduling engine in Phase D' },
        ].map((metric) => (
          <div key={metric.label} className="editorial-card rounded-2xl border-l-4 border-l-teal p-5">
            <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-muted">
              {metric.label}
            </p>
            <p className="mt-2 font-display text-3xl font-semibold text-espresso">{metric.value}</p>
            <p className="mt-1 text-xs text-muted">{metric.hint}</p>
          </div>
        ))}
      </section>

      {/* Structured 3-panel grid */}
      <div className="grid gap-5 lg:grid-cols-12">
        <section className="editorial-card rounded-3xl p-6 lg:col-span-5">
          <div className="flex items-center justify-between">
            <h2 className="font-heading text-xl text-espresso">Company Profile</h2>
            <Building2 className="h-5 w-5 text-teal" />
          </div>
          <dl className="mt-4 divide-y divide-border/70 text-sm">
            <div className="flex justify-between py-2.5">
              <dt className="text-muted">Organization</dt>
              <dd className="font-medium text-espresso">{recruiterProfile?.company_name ?? '—'}</dd>
            </div>
            <div className="flex justify-between py-2.5">
              <dt className="text-muted">Industry</dt>
              <dd className="font-medium text-espresso">{recruiterProfile?.industry ?? '—'}</dd>
            </div>
            <div className="flex justify-between py-2.5">
              <dt className="text-muted">Website</dt>
              <dd className="max-w-[200px] truncate font-medium text-teal">
                {recruiterProfile?.company_website ?? 'Not added'}
              </dd>
            </div>
            <div className="flex justify-between py-2.5">
              <dt className="text-muted">Contact</dt>
              <dd className="max-w-[200px] truncate font-medium text-espresso">{user?.email}</dd>
            </div>
          </dl>
        </section>

        <section className="editorial-card rounded-3xl p-6 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="font-heading text-xl text-espresso">Recruitment Modules</h2>
            <span className="rounded-full bg-beige/70 px-3 py-1 text-[11px] font-semibold text-espresso">
              Shell Ready
            </span>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <Link
              to="/hr/candidate-ranking"
              className="group rounded-2xl border border-border bg-ivory/60 p-4 transition hover:border-teal"
            >
              <Users className="h-5 w-5 text-teal" />
              <p className="mt-3 text-sm font-semibold text-espresso">Candidate Management</p>
              <p className="mt-1 text-xs text-muted">
                Batch resume upload, ranking, and side-by-side comparison.
              </p>
              <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-teal">
                Open module <ArrowRight className="h-3.5 w-3.5 transition group-hover:translate-x-0.5" />
              </span>
            </Link>

            <Link
              to="/hr/interviews"
              className="group rounded-2xl border border-border bg-ivory/60 p-4 transition hover:border-teal"
            >
              <CalendarClock className="h-5 w-5 text-terracotta" />
              <p className="mt-3 text-sm font-semibold text-espresso">Interview Management</p>
              <p className="mt-1 text-xs text-muted">
                Scheduling, assessment builder, rooms, and analysis reports.
              </p>
              <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-terracotta">
                Open module <ArrowRight className="h-3.5 w-3.5 transition group-hover:translate-x-0.5" />
              </span>
            </Link>
          </div>
        </section>
      </div>
    </div>
  )
}
