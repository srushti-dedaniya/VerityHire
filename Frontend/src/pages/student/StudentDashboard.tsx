import { ArrowRight, BookOpen, FileSearch, Sparkles, UserCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '@/context/AuthContext'

export default function StudentDashboard() {
  const { user, studentProfile } = useAuth()

  const profileFields = [
    user?.full_name,
    user?.email,
    studentProfile?.university_name,
    studentProfile?.degree,
    studentProfile?.department,
    studentProfile?.graduation_year,
    studentProfile?.location,
    studentProfile?.linkedin_url,
    studentProfile?.github_url,
    studentProfile?.bio,
  ]
  const filledCount = profileFields.filter(Boolean).length
  const completionPercent = Math.round((filledCount / profileFields.length) * 100)

  const firstName = user?.full_name?.split(' ')[0] ?? 'there'

  return (
    <div className="animate-fade-in space-y-7">
      {/* Welcoming editorial hero card */}
      <section className="editorial-panel relative overflow-hidden rounded-[2rem] bg-cream p-8">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-12 -top-12 h-52 w-52 rounded-[52%_48%_40%_60%/55%_45%_55%_45%] bg-beige/75"
        />
        <div className="relative flex flex-col justify-between gap-6 md:flex-row md:items-center">
          <div>
            <p className="font-accent text-2xl text-terracotta">Welcome to your studio</p>
            <h1 className="mt-1 font-display text-3xl font-semibold text-espresso sm:text-4xl">
              Good to see you, {firstName}.
            </h1>
            <p className="mt-2 max-w-xl text-sm text-muted">
              {studentProfile?.university_name
                ? `${studentProfile.university_name} · ${studentProfile.degree ?? ''} (${studentProfile.department ?? ''})`
                : 'Your personalized readiness workspace is ready for your upcoming career milestones.'}
            </p>
          </div>
          <Link
            to="/student/resume-analyzer"
            className="inline-flex shrink-0 items-center gap-2 rounded-full bg-terracotta px-6 py-3 text-sm font-semibold text-cream shadow-sm transition hover:bg-terracotta-dark"
          >
            <FileSearch className="h-4 w-4" />
            Analyze Resume
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>

      {/* Profile completion & quick statistics placeholders */}
      <div className="grid gap-5 lg:grid-cols-12">
        <section className="editorial-card rounded-3xl p-6 lg:col-span-5">
          <div className="flex items-center justify-between">
            <h2 className="font-heading text-xl text-espresso">Profile Completion</h2>
            <UserCheck className="h-5 w-5 text-terracotta" />
          </div>
          <p className="mt-2 text-3xl font-semibold text-espresso">{completionPercent}%</p>
          <div className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-beige">
            <div
              className="h-full rounded-full bg-terracotta transition-all duration-500"
              style={{ width: `${completionPercent}%` }}
            />
          </div>
          <p className="mt-3 text-xs leading-relaxed text-muted">
            {filledCount} of {profileFields.length} career profile fields completed. Adding GitHub,
            LinkedIn, and a short bio strengthens future verification steps.
          </p>
        </section>

        <section className="grid gap-4 sm:grid-cols-3 lg:col-span-7">
          {[
            { label: 'Resume Score', value: '—', hint: 'Available in Phase B' },
            { label: 'Skill Matches', value: '—', hint: 'Awaiting first resume' },
            { label: 'Applications', value: '0', hint: 'No active submissions' },
          ].map((stat) => (
            <div key={stat.label} className="editorial-card flex flex-col justify-between rounded-3xl p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-muted">
                {stat.label}
              </p>
              <p className="mt-3 font-display text-3xl font-semibold text-espresso">{stat.value}</p>
              <p className="mt-1 text-xs text-muted">{stat.hint}</p>
            </div>
          ))}
        </section>
      </div>

      {/* Entry points & recent activity placeholder */}
      <div className="grid gap-5 lg:grid-cols-12">
        <section className="editorial-card rounded-3xl p-6 lg:col-span-7">
          <h2 className="font-heading text-xl text-espresso">Recent Activity</h2>
          <div className="mt-4 rounded-2xl border border-dashed border-border bg-ivory/60 px-5 py-10 text-center">
            <Sparkles className="mx-auto h-6 w-6 text-terracotta/70" />
            <p className="mt-2 text-sm font-medium text-espresso">Your story starts here</p>
            <p className="mt-1 text-xs text-muted">
              Account created ({user?.email}). Resume analysis, project verification, and interview
              milestones will appear here as you progress.
            </p>
          </div>
        </section>

        <section className="editorial-card rounded-3xl p-6 lg:col-span-5">
          <h2 className="font-heading text-xl text-espresso">Next Milestones</h2>
          <ul className="mt-4 space-y-3 text-sm">
            <li className="flex items-center justify-between rounded-2xl bg-ivory/75 px-4 py-3">
              <span className="flex items-center gap-2.5 text-espresso">
                <FileSearch className="h-4 w-4 text-terracotta" />
                Resume Analyzer
              </span>
              <span className="text-[11px] font-semibold uppercase text-muted">Phase B</span>
            </li>
            <li className="flex items-center justify-between rounded-2xl bg-ivory/75 px-4 py-3">
              <span className="flex items-center gap-2.5 text-espresso">
                <BookOpen className="h-4 w-4 text-teal" />
                Learning Roadmap
              </span>
              <span className="text-[11px] font-semibold uppercase text-muted">Phase C</span>
            </li>
          </ul>
        </section>
      </div>
    </div>
  )
}
