import {
  ArrowRight,
  BarChart3,
  Briefcase,
  Building2,
  CalendarClock,
  CheckCircle2,
  ClipboardCheck,
  FileStack,
  PlusSquare,
  ShieldCheck,
  Sparkles,
  Users,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { useAuth } from '@/context/AuthContext'
import { phaseEService } from '@/services/phaseEService'

interface OverviewData {
  total_jobs: number
  total_active_jobs: number
  total_applications: number
  applications_this_week: number
  under_review: number
  shortlisted: number
  assessments_pending: number
  interviews_scheduled: number
  interviews_completed: number
  selected: number
}

interface JobSummary {
  id: string
  title: string
  department: string | null
  location: string | null
  work_mode: string
  status: string
  application_count: number
}

const DEMO_OVERVIEW: OverviewData = {
  total_jobs: 6,
  total_active_jobs: 4,
  total_applications: 142,
  applications_this_week: 28,
  under_review: 34,
  shortlisted: 19,
  assessments_pending: 12,
  interviews_scheduled: 8,
  interviews_completed: 14,
  selected: 5,
}

const DEMO_TREND = [
  { date: 'Mon', applications: 12 },
  { date: 'Tue', applications: 19 },
  { date: 'Wed', applications: 16 },
  { date: 'Thu', applications: 24 },
  { date: 'Fri', applications: 31 },
  { date: 'Sat', applications: 18 },
  { date: 'Sun', applications: 22 },
]

const DEMO_FUNNEL = [
  { stage: 'Applied', count: 142 },
  { stage: 'Review', count: 68 },
  { stage: 'Shortlisted', count: 32 },
  { stage: 'Assessed', count: 19 },
  { stage: 'Interview', count: 12 },
  { stage: 'Selected', count: 5 },
]

const DEMO_JOBS: JobSummary[] = [
  { id: 'demo-1', title: 'Full-Stack Software Engineer', department: 'Engineering', location: 'Bengaluru', work_mode: 'hybrid', status: 'published', application_count: 54 },
  { id: 'demo-2', title: 'Backend Python Developer', department: 'Platform', location: 'Remote', work_mode: 'remote', status: 'published', application_count: 39 },
  { id: 'demo-3', title: 'Data Analyst Intern', department: 'Analytics', location: 'Pune', work_mode: 'hybrid', status: 'published', application_count: 31 },
  { id: 'demo-4', title: 'Frontend UI Engineer', department: 'Design Eng', location: 'Mumbai', work_mode: 'onsite', status: 'published', application_count: 18 },
]

const DEMO_CANDIDATES = [
  {
    name: 'Riya Deshmukh',
    role: 'Full-Stack Software Engineer',
    stage: 'Shortlisted',
    match: 91,
    quality: 88,
    evidence: 86,
    skills: ['React', 'Node.js', 'PostgreSQL'],
    verifiedSources: 'GitHub · Live Demo',
  },
  {
    name: 'Kabir Malhotra',
    role: 'Backend Python Developer',
    stage: 'Interview Scheduled',
    match: 88,
    quality: 85,
    evidence: 82,
    skills: ['Python', 'FastAPI', 'Docker'],
    verifiedSources: 'GitHub · Certificate',
  },
  {
    name: 'Ananya Rao',
    role: 'Data Analyst Intern',
    stage: 'Assessment Pending',
    match: 84,
    quality: 83,
    evidence: 76,
    skills: ['SQL', 'Python', 'Power BI'],
    verifiedSources: 'Live Project',
  },
  {
    name: 'Dev Patel',
    role: 'Frontend UI Engineer',
    stage: 'Under Review',
    match: 79,
    quality: 80,
    evidence: 71,
    skills: ['TypeScript', 'React', 'Tailwind'],
    verifiedSources: 'GitHub',
  },
]

const DEMO_BATCHES = [
  {
    name: 'Batch #12 · Full-Stack Cohort',
    jd: 'Full-Stack Software Engineer',
    total: 48,
    processed: 48,
    shortlisted: 11,
    avgMatch: 76,
    status: 'Completed',
  },
  {
    name: 'Batch #11 · Backend Python',
    jd: 'Backend Python Developer',
    total: 35,
    processed: 35,
    shortlisted: 8,
    avgMatch: 72,
    status: 'Completed',
  },
  {
    name: 'Batch #10 · Data Interns',
    jd: 'Data Analyst Intern',
    total: 29,
    processed: 22,
    shortlisted: 5,
    avgMatch: 69,
    status: 'Processing',
  },
]

const DEMO_INTERVIEWS = [
  { candidate: 'Kabir Malhotra', type: 'Technical Interview', time: 'Today · 4:00 PM IST', status: 'Confirmed' },
  { candidate: 'Riya Deshmukh', type: 'System Design', time: 'Tomorrow · 11:00 AM IST', status: 'Invited' },
  { candidate: 'Ananya Rao', type: 'Project Discussion', time: 'Mon · 2:30 PM IST', status: 'Pending' },
]

const DEMO_ASSESSMENTS = [
  { title: 'Backend Python & SQL Challenge', assigned: 18, submitted: 14, avgScore: '78%' },
  { title: 'React & TypeScript UI Task', assigned: 22, submitted: 19, avgScore: '82%' },
]

export default function HRDashboard() {
  const { user, recruiterProfile } = useAuth()
  const [liveOverview, setLiveOverview] = useState<OverviewData | null>(null)
  const [liveJobs, setLiveJobs] = useState<JobSummary[]>([])
  const [liveTrend, setLiveTrend] = useState<Array<{ date: string; applications: number }>>([])
  const [liveFunnel, setLiveFunnel] = useState<Array<{ stage: string; count: number }>>([])

  useEffect(() => {
    let active = true
    const fetchAll = async () => {
      try {
        const [ov, jobs, apps, conv] = await Promise.all([
          phaseEService.getAnalyticsOverview?.(),
          phaseEService.listHRJobs?.(),
          phaseEService.getAnalyticsApplications?.(undefined, 14),
          phaseEService.getAnalyticsConversion?.(),
        ])
        if (!active) return
        if (ov) setLiveOverview(ov)
        if (Array.isArray(jobs)) setLiveJobs(jobs)
        if (Array.isArray(apps?.over_time)) setLiveTrend(apps.over_time)
        if (Array.isArray(conv?.funnel)) setLiveFunnel(conv.funnel)
      } catch {
        // Leave null so workspace gracefully shows clearly-badged sample preview
      }
    }
    fetchAll()
    return () => {
      active = false
    }
  }, [])

  const hasLiveData = Boolean(
    liveOverview && (liveOverview.total_jobs > 0 || liveOverview.total_applications > 0),
  )
  const overview = hasLiveData && liveOverview ? liveOverview : DEMO_OVERVIEW
  const jobs = hasLiveData ? liveJobs.slice(0, 4) : DEMO_JOBS
  const trendData = hasLiveData && liveTrend.length > 0 ? liveTrend : DEMO_TREND
  const funnelData = hasLiveData && liveFunnel.some((f) => f.count > 0) ? liveFunnel : DEMO_FUNNEL

  const kpis = [
    {
      label: 'Active Roles',
      value: String(overview.total_active_jobs),
      hint: `${overview.total_jobs} total roles in workspace`,
      icon: Briefcase,
    },
    {
      label: 'Total Applicants',
      value: String(overview.total_applications),
      hint: `+${overview.applications_this_week} received this week`,
      icon: Users,
    },
    {
      label: 'Shortlisted',
      value: String(overview.shortlisted),
      hint: `${overview.assessments_pending} assessments pending`,
      icon: ShieldCheck,
    },
    {
      label: 'Interviews Scheduled',
      value: String(overview.interviews_scheduled),
      hint: `${overview.selected} candidates selected`,
      icon: CalendarClock,
    },
  ]

  return (
    <div className="animate-fade-in space-y-6">
      {/* Structured header strip */}
      <section className="editorial-panel flex flex-col justify-between gap-5 rounded-3xl p-7 md:flex-row md:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-teal">
              Recruitment Overview
            </p>
            {!hasLiveData && (
              <span className="inline-flex items-center gap-1 rounded-full bg-terracotta/10 px-2.5 py-0.5 text-[11px] font-semibold text-terracotta">
                <Sparkles className="h-3 w-3" />
                Demo Preview
              </span>
            )}
          </div>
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
            to="/hr/batch-upload"
            className="inline-flex items-center gap-2 rounded-full border border-border bg-cream px-5 py-2.5 text-sm font-semibold text-espresso transition hover:bg-beige/60"
          >
            <FileStack className="h-4 w-4" />
            Screen Resumes
          </Link>
        </div>
      </section>

      {!hasLiveData && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-teal/25 bg-teal/5 px-5 py-3 text-xs text-teal">
          <span>
            Showing <strong>sample recruitment metrics</strong> so you can explore the layout. Live
            numbers replace this automatically as soon as you publish your first job.
          </span>
          <Link to="/hr/create-job" className="font-semibold underline underline-offset-2">
            Post your first role →
          </Link>
        </div>
      )}

      {/* KPI row */}
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {kpis.map(({ label, value, hint, icon: Icon }) => (
          <div key={label} className="editorial-card rounded-2xl border-l-4 border-l-teal p-5">
            <div className="flex items-center justify-between">
              <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-muted">
                {label}
              </p>
              <Icon className="h-4 w-4 text-teal/75" />
            </div>
            <p className="mt-2 font-display text-3xl font-semibold text-espresso">{value}</p>
            <p className="mt-1 text-xs text-muted">{hint}</p>
          </div>
        ))}
      </section>

      {/* Live / Preview Analytics Charts */}
      <div className="grid gap-5 lg:grid-cols-12">
        <section className="editorial-card rounded-3xl p-6 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="font-heading text-xl text-espresso">Applicant Activity</h2>
            <Link to="/hr/analytics" className="text-xs font-semibold text-teal hover:underline">
              Full Analytics
            </Link>
          </div>
          <div className="mt-4 h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5D5C1" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="applications"
                  stroke="#174D49"
                  strokeWidth={2.5}
                  dot={{ r: 3 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="editorial-card rounded-3xl p-6 lg:col-span-5">
          <div className="flex items-center justify-between">
            <h2 className="font-heading text-xl text-espresso">Hiring Funnel</h2>
            <BarChart3 className="h-4 w-4 text-terracotta" />
          </div>
          <div className="mt-4 h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={funnelData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5D5C1" />
                <XAxis dataKey="stage" tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#A95635" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* Open Roles + Top Candidates / Company Snapshot */}
      <div className="grid gap-5 lg:grid-cols-12">
        <section className="editorial-card rounded-3xl p-6 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="font-heading text-xl text-espresso">Active Job Postings</h2>
            <Link to="/hr/jobs" className="text-xs font-semibold text-teal hover:underline">
              Manage Jobs →
            </Link>
          </div>
          <div className="mt-4 divide-y divide-border/70">
            {jobs.map((job) => (
              <div key={job.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <p className="text-sm font-semibold text-espresso">{job.title}</p>
                  <p className="text-xs text-muted">
                    {job.department ?? 'General'} · {job.location ?? 'Flexible'} · {job.work_mode}
                  </p>
                </div>
                <div className="flex items-center gap-2.5">
                  <span className="rounded-full bg-teal/10 px-3 py-1 text-xs font-semibold text-teal">
                    {job.application_count} applicants
                  </span>
                  {hasLiveData ? (
                    <Link
                      to={`/hr/jobs/${job.id}/pipeline`}
                      className="text-xs font-semibold text-terracotta hover:underline"
                    >
                      Pipeline
                    </Link>
                  ) : (
                    <span className="text-[11px] font-medium capitalize text-muted">
                      {job.status}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </section>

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
              <dd className="font-medium text-espresso">{recruiterProfile?.industry ?? 'Technology'}</dd>
            </div>
            <div className="flex justify-between py-2.5">
              <dt className="text-muted">Website</dt>
              <dd className="max-w-[200px] truncate font-medium text-teal">
                {recruiterProfile?.company_website ?? 'Add in profile'}
              </dd>
            </div>
            <div className="flex justify-between py-2.5">
              <dt className="text-muted">Contact</dt>
              <dd className="max-w-[200px] truncate font-medium text-espresso">{user?.email}</dd>
            </div>
          </dl>
          <Link
            to="/hr/company-profile"
            className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-teal hover:underline"
          >
            Edit company details <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </section>
      </div>

      {/* Batch Screening Snapshot */}
      <section className="editorial-card rounded-3xl p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="font-heading text-xl text-espresso">Batch Resume Screening</h2>
              {!hasLiveData && (
                <span className="rounded-full bg-beige/70 px-2.5 py-0.5 text-[11px] font-semibold text-espresso">
                  Sample Data
                </span>
              )}
            </div>
            <p className="mt-0.5 text-xs text-muted">
              Screen multiple candidate resumes against one job description with explainable rankings.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/hr/batch-upload"
              className="inline-flex items-center gap-1.5 rounded-full bg-teal px-4 py-2 text-xs font-semibold text-cream transition hover:bg-teal-dark"
            >
              <FileStack className="h-3.5 w-3.5" />
              New Batch Upload
            </Link>
            <Link
              to="/hr/candidate-comparison"
              className="inline-flex items-center gap-1.5 rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso transition hover:bg-beige/60"
            >
              Compare Candidates
            </Link>
          </div>
        </div>

        <div className="mt-4 grid gap-4 md:grid-cols-3">
          {DEMO_BATCHES.map((batch) => {
            const pct = Math.round((batch.processed / batch.total) * 100)
            return (
              <div
                key={batch.name}
                className="rounded-2xl border border-border bg-ivory/65 p-4"
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="text-sm font-semibold text-espresso">{batch.name}</p>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                      batch.status === 'Completed'
                        ? 'bg-teal/15 text-teal'
                        : 'bg-terracotta/15 text-terracotta'
                    }`}
                  >
                    {batch.status}
                  </span>
                </div>
                <p className="mt-0.5 text-xs text-muted">{batch.jd}</p>
                <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-beige">
                  <div
                    className="h-full rounded-full bg-teal"
                    style={{ width: `${pct}%` }}
                  />
                </div>
                <div className="mt-3 grid grid-cols-3 gap-2 text-center text-[11px]">
                  <div className="rounded-xl bg-cream py-1.5">
                    <p className="text-muted">Resumes</p>
                    <p className="font-bold text-espresso">
                      {batch.processed}/{batch.total}
                    </p>
                  </div>
                  <div className="rounded-xl bg-cream py-1.5">
                    <p className="text-muted">Shortlisted</p>
                    <p className="font-bold text-teal">{batch.shortlisted}</p>
                  </div>
                  <div className="rounded-xl bg-cream py-1.5">
                    <p className="text-muted">Avg Match</p>
                    <p className="font-bold text-terracotta">{batch.avgMatch}%</p>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      </section>

      {/* Candidate Ranking & Evidence Table */}
      <section className="editorial-card rounded-3xl p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="font-heading text-xl text-espresso">Top Ranked Candidates</h2>
              <span className="rounded-full bg-beige/70 px-2.5 py-0.5 text-[11px] font-semibold text-espresso">
                Sample Ranking
              </span>
            </div>
            <p className="mt-0.5 text-xs text-muted">
              Separate Match, Resume Quality, and Evidence Coverage scores with consent-scoped proof.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link
              to="/hr/candidate-ranking"
              className="text-xs font-semibold text-teal hover:underline"
            >
              Full Ranking →
            </Link>
            <Link
              to="/hr/evidence-reports"
              className="text-xs font-semibold text-terracotta hover:underline"
            >
              Evidence Reports →
            </Link>
          </div>
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[700px] text-left text-sm">
            <thead>
              <tr className="border-b border-border/70 text-[11px] uppercase tracking-wider text-muted">
                <th className="pb-2.5">Rank &amp; Candidate</th>
                <th className="pb-2.5">Matched Skills</th>
                <th className="pb-2.5">Evidence Sources</th>
                <th className="pb-2.5 text-center">Match</th>
                <th className="pb-2.5 text-center">Quality</th>
                <th className="pb-2.5 text-center">Evidence</th>
                <th className="pb-2.5 text-right">Stage</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/50">
              {DEMO_CANDIDATES.map((cand, idx) => (
                <tr key={cand.name} className="hover:bg-ivory/50">
                  <td className="py-3">
                    <p className="font-semibold text-espresso">
                      <span className="mr-2 text-xs text-muted">#{idx + 1}</span>
                      {cand.name}
                    </p>
                    <p className="text-xs text-muted">{cand.role}</p>
                  </td>
                  <td className="py-3">
                    <div className="flex flex-wrap gap-1">
                      {cand.skills.map((skill) => (
                        <span
                          key={skill}
                          className="rounded-full bg-ivory px-2 py-0.5 text-[11px] font-medium text-espresso"
                        >
                          {skill}
                        </span>
                      ))}
                    </div>
                  </td>
                  <td className="py-3 text-xs text-teal">{cand.verifiedSources}</td>
                  <td className="py-3 text-center font-bold text-teal">{cand.match}%</td>
                  <td className="py-3 text-center font-semibold text-espresso">{cand.quality}%</td>
                  <td className="py-3 text-center font-semibold text-terracotta">
                    {cand.evidence}%
                  </td>
                  <td className="py-3 text-right">
                    <span className="rounded-full bg-teal/10 px-2.5 py-0.5 text-[11px] font-semibold text-teal">
                      {cand.stage}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Assessments, Upcoming Interviews & Quick Actions */}
      <div className="grid gap-5 lg:grid-cols-12">
        <section className="editorial-card rounded-3xl p-6 lg:col-span-6">
          <div className="flex items-center justify-between">
            <h2 className="font-heading text-xl text-espresso">Upcoming Interviews</h2>
            <Link to="/hr/interviews" className="text-xs font-semibold text-teal hover:underline">
              Schedule →
            </Link>
          </div>
          <ul className="mt-4 space-y-3">
            {DEMO_INTERVIEWS.map((iv) => (
              <li
                key={iv.candidate}
                className="flex flex-wrap items-center justify-between gap-2 rounded-2xl bg-ivory/75 px-4 py-3 text-xs"
              >
                <div>
                  <p className="font-semibold text-espresso">
                    {iv.candidate} · <span className="font-normal text-muted">{iv.type}</span>
                  </p>
                  <p className="mt-0.5 text-muted">{iv.time}</p>
                </div>
                <span className="rounded-full bg-teal/10 px-2.5 py-0.5 font-semibold text-teal">
                  {iv.status}
                </span>
              </li>
            ))}
          </ul>
        </section>

        <section className="editorial-card rounded-3xl p-6 lg:col-span-6">
          <div className="flex items-center justify-between">
            <h2 className="font-heading text-xl text-espresso">Coding Assessments</h2>
            <Link
              to="/hr/assessment-builder"
              className="text-xs font-semibold text-terracotta hover:underline"
            >
              Builder →
            </Link>
          </div>
          <div className="mt-4 space-y-3">
            {DEMO_ASSESSMENTS.map((a) => (
              <div key={a.title} className="rounded-2xl bg-ivory/75 p-4 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-semibold text-espresso">{a.title}</p>
                  <span className="rounded-full bg-terracotta/15 px-2.5 py-0.5 font-semibold text-terracotta">
                    Avg {a.avgScore}
                  </span>
                </div>
                <p className="mt-1 text-muted">
                  {a.submitted} of {a.assigned} candidates submitted
                </p>
                <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-beige">
                  <div
                    className="h-full rounded-full bg-terracotta"
                    style={{ width: `${Math.round((a.submitted / a.assigned) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Quick Actions */}
      <section className="editorial-card rounded-3xl p-6">
        <h2 className="font-heading text-xl text-espresso">All Recruitment Tools</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { to: '/hr/candidate-ranking', label: 'Candidate Ranking', icon: Users, desc: 'Compare screened matches' },
            { to: '/hr/assessment-builder', label: 'Assessments', icon: ClipboardCheck, desc: 'Build coding challenges' },
            { to: '/hr/interviews', label: 'Interviews', icon: CalendarClock, desc: 'Schedule & host calls' },
            { to: '/hr/offers', label: 'Offers', icon: CheckCircle2, desc: 'Send & track decisions' },
          ].map(({ to, label, icon: Icon, desc }) => (
            <Link
              key={to}
              to={to}
              className="group rounded-2xl border border-border bg-ivory/60 p-4 transition hover:border-teal"
            >
              <Icon className="h-5 w-5 text-teal" />
              <p className="mt-2.5 text-sm font-semibold text-espresso">{label}</p>
              <p className="mt-0.5 text-xs text-muted">{desc}</p>
            </Link>
          ))}
        </div>
      </section>
    </div>
  )
}
