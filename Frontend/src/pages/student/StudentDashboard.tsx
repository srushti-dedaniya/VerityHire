import {
  ArrowRight,
  BookOpen,
  Briefcase,
  Code2,
  Compass,
  FileSearch,
  GitBranch,
  Sparkles,
  TrendingUp,
  UserCheck,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { useAuth } from '@/context/AuthContext'
import { phaseEService } from '@/services/phaseEService'

const DEMO_SKILL_SCORES = [
  { skill: 'JavaScript', score: 86 },
  { skill: 'React', score: 82 },
  { skill: 'Python', score: 74 },
  { skill: 'SQL', score: 68 },
  { skill: 'Docker', score: 45 },
]

const DEMO_ACTIVITY = [
  { title: 'Analyzed resume for Full-Stack Engineer', time: 'Sample · 2h ago', tone: 'bg-terracotta' },
  { title: 'Verified 3 public project repositories', time: 'Sample · Yesterday', tone: 'bg-teal' },
  { title: 'Completed Week 2 React roadmap milestone', time: 'Sample · 3d ago', tone: 'bg-terracotta' },
  { title: 'Shortlisted for Backend Intern role', time: 'Sample · 5d ago', tone: 'bg-teal' },
]

export default function StudentDashboard() {
  const { user, studentProfile } = useAuth()
  const [liveAppsCount, setLiveAppsCount] = useState<number | null>(null)
  const [liveOffersCount, setLiveOffersCount] = useState<number | null>(null)

  useEffect(() => {
    let active = true
    Promise.all([
      phaseEService.listStudentApplications?.(),
      phaseEService.listStudentOffers?.(),
    ])
      .then(([apps, offers]) => {
        if (!active) return
        if (Array.isArray(apps)) setLiveAppsCount(apps.length)
        if (Array.isArray(offers)) setLiveOffersCount(offers.length)
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])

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
  const isDemo = (liveAppsCount ?? 0) === 0

  return (
    <div className="animate-fade-in space-y-6">
      {/* Welcoming editorial hero card */}
      <section className="editorial-panel relative overflow-hidden rounded-[2rem] bg-cream p-8">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-12 -top-12 h-52 w-52 rounded-[52%_48%_40%_60%/55%_45%_55%_45%] bg-beige/75"
        />
        <div className="relative flex flex-col justify-between gap-6 md:flex-row md:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <p className="font-accent text-2xl text-terracotta">Welcome to your studio</p>
              {isDemo && (
                <span className="inline-flex items-center gap-1 rounded-full bg-teal/10 px-2.5 py-0.5 text-[11px] font-semibold text-teal">
                  <Sparkles className="h-3 w-3" />
                  Demo Preview
                </span>
              )}
            </div>
            <h1 className="mt-1 font-display text-3xl font-semibold text-espresso sm:text-4xl">
              Good to see you, {firstName}.
            </h1>
            <p className="mt-2 max-w-xl text-sm text-muted">
              {studentProfile?.university_name
                ? `${studentProfile.university_name} · ${studentProfile.degree ?? ''} (${studentProfile.department ?? ''})`
                : 'Your personalized readiness workspace is ready for your upcoming career milestones.'}
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link
              to="/student/resume-analyzer"
              className="inline-flex shrink-0 items-center gap-2 rounded-full bg-terracotta px-6 py-3 text-sm font-semibold text-cream shadow-sm transition hover:bg-terracotta-dark"
            >
              <FileSearch className="h-4 w-4" />
              Analyze Resume
            </Link>
            <Link
              to="/student/jobs"
              className="inline-flex shrink-0 items-center gap-2 rounded-full border border-border bg-ivory px-5 py-3 text-sm font-semibold text-espresso transition hover:bg-beige/60"
            >
              <Compass className="h-4 w-4" />
              Browse Jobs
            </Link>
          </div>
        </div>
      </section>

      {isDemo && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-terracotta/25 bg-terracotta/5 px-5 py-3 text-xs text-terracotta">
          <span>
            Showing <strong>sample readiness metrics</strong> so you can preview your workspace.
            Upload a resume or apply to a role to populate your live numbers.
          </span>
          <Link to="/student/resume-analyzer" className="font-semibold underline underline-offset-2">
            Upload your resume →
          </Link>
        </div>
      )}

      {/* Profile completion & quick statistics */}
      <div className="grid gap-5 lg:grid-cols-12">
        <section className="editorial-card rounded-3xl p-6 lg:col-span-4">
          <div className="flex items-center justify-between">
            <h2 className="font-heading text-xl text-espresso">Profile Completion</h2>
            <UserCheck className="h-5 w-5 text-terracotta" />
          </div>
          <p className="mt-2 font-display text-3xl font-semibold text-espresso">
            {completionPercent}%
          </p>
          <div className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-beige">
            <div
              className="h-full rounded-full bg-terracotta transition-all duration-500"
              style={{ width: `${completionPercent}%` }}
            />
          </div>
          <p className="mt-3 text-xs leading-relaxed text-muted">
            {filledCount} of {profileFields.length} career profile fields completed. Add LinkedIn,
            GitHub, and a short bio to strengthen your profile.
          </p>
        </section>

        <section className="grid gap-4 sm:grid-cols-3 lg:col-span-8">
          {[
            { label: 'Resume Quality', value: '84%', hint: isDemo ? 'Sample score' : 'Latest scan' },
            { label: 'Job Match Avg', value: '78%', hint: isDemo ? 'Sample alignment' : 'Across saved roles' },
            {
              label: 'Applications',
              value: String(isDemo ? 6 : liveAppsCount ?? 0),
              hint: isDemo
                ? 'Sample · 2 shortlisted'
                : `${liveOffersCount ?? 0} offer(s) received`,
            },
          ].map((stat) => (
            <div
              key={stat.label}
              className="editorial-card flex flex-col justify-between rounded-3xl p-5"
            >
              <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-muted">
                {stat.label}
              </p>
              <p className="mt-3 font-display text-3xl font-semibold text-espresso">{stat.value}</p>
              <p className="mt-1 text-xs text-muted">{stat.hint}</p>
            </div>
          ))}
        </section>
      </div>

      {/* Skill Readiness Chart & Recent Activity */}
      <div className="grid gap-5 lg:grid-cols-12">
        <section className="editorial-card rounded-3xl p-6 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="font-heading text-xl text-espresso">Skill Readiness Snapshot</h2>
            <Link to="/student/skill-gap" className="text-xs font-semibold text-terracotta hover:underline">
              Open Skill Gap →
            </Link>
          </div>
          <div className="mt-4 h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={DEMO_SKILL_SCORES} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E5D5C1" />
                <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="skill" width={80} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="score" fill="#174D49" radius={[0, 8, 8, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="editorial-card rounded-3xl p-6 lg:col-span-5">
          <h2 className="font-heading text-xl text-espresso">Recent Activity</h2>
          <ul className="mt-4 space-y-3">
            {DEMO_ACTIVITY.map((item) => (
              <li
                key={item.title}
                className="flex items-start gap-3 rounded-2xl bg-ivory/75 px-4 py-3 text-xs"
              >
                <span className={`mt-1 h-2 w-2 shrink-0 rounded-full ${item.tone}`} />
                <div>
                  <p className="font-medium text-espresso">{item.title}</p>
                  <p className="mt-0.5 text-muted">{item.time}</p>
                </div>
              </li>
            ))}
          </ul>
        </section>
      </div>

      {/* Quick Module Launchpad */}
      <section className="editorial-card rounded-3xl p-6">
        <div className="flex items-center justify-between">
          <h2 className="font-heading text-xl text-espresso">Explore Your Workspace</h2>
          <TrendingUp className="h-4 w-4 text-teal" />
        </div>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { to: '/student/github', label: 'GitHub Evidence', icon: GitBranch, desc: 'Verify repositories & stack' },
            { to: '/student/roadmap', label: 'Learning Roadmap', icon: BookOpen, desc: 'Close targeted skill gaps' },
            { to: '/student/coding-assessments', label: 'Coding Tests', icon: Code2, desc: 'Practice & assigned tasks' },
            { to: '/student/applications', label: 'My Applications', icon: Briefcase, desc: 'Track status & offers' },
          ].map(({ to, label, icon: Icon, desc }) => (
            <Link
              key={to}
              to={to}
              className="group rounded-2xl border border-border bg-ivory/60 p-4 transition hover:border-terracotta"
            >
              <Icon className="h-5 w-5 text-terracotta" />
              <p className="mt-2.5 text-sm font-semibold text-espresso">{label}</p>
              <p className="mt-0.5 text-xs text-muted">{desc}</p>
              <span className="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-teal">
                Open <ArrowRight className="h-3 w-3 transition group-hover:translate-x-0.5" />
              </span>
            </Link>
          ))}
        </div>
      </section>
    </div>
  )
}
