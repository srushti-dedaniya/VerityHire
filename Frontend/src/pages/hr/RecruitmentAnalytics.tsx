import { AlertCircle, BarChart3 } from 'lucide-react'
import { useEffect, useState } from 'react'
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
import FullPageLoader from '@/components/common/FullPageLoader'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseEService } from '@/services/phaseEService'

interface OverviewMetrics {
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
  rejected: number
  withdrawn: number
}

interface AppsAnalytics {
  over_time: Array<{ date: string; applications: number }>
  by_job: Array<{ job_id: string; job_title: string; applications: number }>
}

interface PipelineAnalytics {
  stages: Array<{ stage: string; count: number }>
  avg_hours_in_stage: Array<{ stage: string; avg_hours: number }>
}

interface ConversionAnalytics {
  funnel: Array<{ stage: string; count: number }>
  assessment_total: number
  assessment_completed: number
  assessment_completion_rate: number
  interview_total: number
  interview_completed: number
  interview_completion_rate: number
}

export default function RecruitmentAnalytics() {
  const [jobs, setJobs] = useState<Array<{ id: string; title: string }>>([])
  const [jobId, setJobId] = useState('')
  const [days, setDays] = useState(30)
  const [overview, setOverview] = useState<OverviewMetrics | null>(null)
  const [appsData, setAppsData] = useState<AppsAnalytics | null>(null)
  const [pipeData, setPipeData] = useState<PipelineAnalytics | null>(null)
  const [convData, setConvData] = useState<ConversionAnalytics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    phaseEService
      .listHRJobs()
      .then((res) => setJobs(res ?? []))
      .catch(() => {})
  }, [])

  useEffect(() => {
    setLoading(true)
    setError(null)
    const jid = jobId || undefined
    Promise.all([
      phaseEService.getAnalyticsOverview(jid),
      phaseEService.getAnalyticsApplications(jid, days),
      phaseEService.getAnalyticsPipeline(jid),
      phaseEService.getAnalyticsConversion(jid),
    ])
      .then(([ov, ap, pi, co]) => {
        setOverview(ov)
        setAppsData(ap)
        setPipeData(pi)
        setConvData(co)
      })
      .catch((err) => setError(extractApiErrorMessage(err, 'Could not load hiring analytics.')))
      .finally(() => setLoading(false))
  }, [jobId, days])

  if (loading && !overview) return <FullPageLoader message="Aggregating hiring analytics…" />

  const kpis = overview
    ? [
        { label: 'Published Jobs', value: overview.total_active_jobs },
        { label: 'Total Applications', value: overview.total_applications },
        { label: 'This Week', value: overview.applications_this_week },
        { label: 'Shortlisted', value: overview.shortlisted },
        { label: 'Interviews Scheduled', value: overview.interviews_scheduled },
        { label: 'Selected', value: overview.selected },
        { label: 'Rejected', value: overview.rejected },
        { label: 'Withdrawn', value: overview.withdrawn },
      ]
    : []

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-teal">
            Analytics
          </p>
          <h1 className="font-display text-3xl font-semibold text-espresso">
            Hiring Analytics
          </h1>
          <p className="mt-1 text-sm text-muted">
            Live PostgreSQL aggregations scoped strictly to your posted jobs.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select
            aria-label="Filter analytics by job"
            value={jobId}
            onChange={(e) => setJobId(e.target.value)}
            className="rounded-full border border-border bg-cream px-3.5 py-2 text-xs font-medium"
          >
            <option value="">All My Jobs</option>
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>
                {j.title}
              </option>
            ))}
          </select>
          <select
            aria-label="Date range"
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="rounded-full border border-border bg-cream px-3.5 py-2 text-xs font-medium"
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
          </select>
        </div>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {kpis.map((k) => (
          <div key={k.label} className="editorial-card rounded-2xl p-4">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-muted">{k.label}</p>
            <p className="mt-1 font-display text-3xl font-semibold text-espresso">{k.value}</p>
          </div>
        ))}
      </div>

      {convData && (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="editorial-card rounded-2xl p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-teal">
              Assessment Completion Rate
            </p>
            <p className="mt-1 font-display text-3xl font-semibold text-espresso">
              {convData.assessment_completion_rate}%
            </p>
            <p className="text-xs text-muted">
              {convData.assessment_completed} of {convData.assessment_total} assigned assessments submitted
            </p>
          </div>
          <div className="editorial-card rounded-2xl p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-terracotta">
              Interview Completion Rate
            </p>
            <p className="mt-1 font-display text-3xl font-semibold text-espresso">
              {convData.interview_completion_rate}%
            </p>
            <p className="text-xs text-muted">
              {convData.interview_completed} of {convData.interview_total} scheduled interviews completed
            </p>
          </div>
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-2">
        <section className="editorial-card rounded-3xl p-6">
          <h2 className="font-heading text-lg text-espresso">Applications Over Time</h2>
          {appsData && appsData.over_time.length > 0 ? (
            <div className="mt-4 h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={appsData.over_time}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5D5C1" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="applications" stroke="#174D49" strokeWidth={2.5} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-52 flex-col items-center justify-center text-xs text-muted">
              <BarChart3 className="mb-2 h-6 w-6 text-teal/50" />
              No applications received in this period.
            </div>
          )}
        </section>

        <section className="editorial-card rounded-3xl p-6">
          <h2 className="font-heading text-lg text-espresso">Hiring Conversion Funnel</h2>
          {convData && convData.funnel.some((f) => f.count > 0) ? (
            <div className="mt-4 h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={convData.funnel}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5D5C1" />
                  <XAxis dataKey="stage" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#A95635" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-52 flex-col items-center justify-center text-xs text-muted">
              <BarChart3 className="mb-2 h-6 w-6 text-terracotta/50" />
              Funnel metrics appear once candidates apply.
            </div>
          )}
        </section>

        <section className="editorial-card rounded-3xl p-6">
          <h2 className="font-heading text-lg text-espresso">Candidates by Stage</h2>
          {pipeData && pipeData.stages.some((s) => s.count > 0) ? (
            <div className="mt-4 h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={pipeData.stages.map((s) => ({
                    ...s,
                    stage: s.stage.replace(/_/g, ' '),
                  }))}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5D5C1" />
                  <XAxis dataKey="stage" tick={{ fontSize: 10 }} interval={0} angle={-20} textAnchor="end" height={55} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#174D49" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="py-12 text-center text-xs text-muted">No active pipeline entries yet.</p>
          )}
        </section>

        <section className="editorial-card rounded-3xl p-6">
          <h2 className="font-heading text-lg text-espresso">Applications by Job</h2>
          {appsData && appsData.by_job.length > 0 ? (
            <ul className="mt-4 space-y-2.5 text-sm">
              {appsData.by_job.map((item) => (
                <li
                  key={item.job_id}
                  className="flex items-center justify-between rounded-xl bg-ivory px-4 py-2.5"
                >
                  <span className="font-medium text-espresso">{item.job_title}</span>
                  <span className="rounded-full bg-teal/15 px-2.5 py-0.5 text-xs font-bold text-teal">
                    {item.applications}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="py-12 text-center text-xs text-muted">No job application counts yet.</p>
          )}
        </section>
      </div>
    </div>
  )
}
