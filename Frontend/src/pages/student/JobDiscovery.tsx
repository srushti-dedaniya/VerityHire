import { AlertCircle, Bookmark, BookmarkCheck, Briefcase, CheckCircle2, MapPin, Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import FullPageLoader from '@/components/common/FullPageLoader'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseEService } from '@/services/phaseEService'

interface JobItem {
  id: string
  title: string
  company_name: string
  location: string | null
  work_mode: string
  employment_type: string
  required_skills: string[]
  application_deadline: string | null
  is_saved: boolean
  has_applied: boolean
  description: string
  match_preview?: {
    match_indicator_percent: number | null
    matched_required_skills: string[]
    missing_required_skills: string[]
    disclaimer: string
  } | null
}

export default function JobDiscovery() {
  const [jobs, setJobs] = useState<JobItem[]>([])
  const [search, setSearch] = useState('')
  const [workMode, setWorkMode] = useState('')
  const [sort, setSort] = useState('newest')
  const [loading, setLoading] = useState(true)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loadJobs = () => {
    setLoading(true)
    phaseEService
      .discoverJobs({ search: search || undefined, work_mode: workMode || undefined, sort })
      .then((res) => setJobs(res.items ?? []))
      .catch((err) => setError(extractApiErrorMessage(err, 'Could not load jobs.')))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadJobs()
  }, [workMode, sort])

  const handleToggleSave = async (job: JobItem) => {
    if (job.is_saved) {
      await phaseEService.unsaveJob(job.id)
    } else {
      await phaseEService.saveJob(job.id)
    }
    setJobs((prev) => prev.map((j) => (j.id === job.id ? { ...j, is_saved: !j.is_saved } : j)))
  }

  const handleApply = async (job: JobItem) => {
    setError(null)
    setMessage(null)
    try {
      const app = await phaseEService.applyToJob({ job_id: job.id })
      setMessage(`Applied to ${job.title} (Ref: ${app.reference_id}).`)
      setJobs((prev) => prev.map((j) => (j.id === job.id ? { ...j, has_applied: true } : j)))
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not submit application.'))
    }
  }

  if (loading && jobs.length === 0) return <FullPageLoader message="Finding open roles…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <p className="font-accent text-2xl text-terracotta">Opportunities</p>
        <h1 className="font-display text-3xl font-semibold text-espresso sm:text-4xl">
          Discover Jobs
        </h1>
        <p className="mt-1 text-sm text-muted">
          Match indicators summarize transparent skill alignment — they never guarantee selection or
          auto-reject candidates.
        </p>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {message && (
        <div role="status" className="flex items-start gap-2 rounded-2xl border border-teal/30 bg-teal/5 px-4 py-3 text-sm text-teal">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{message}</span>
        </div>
      )}

      <div className="editorial-card flex flex-wrap items-center gap-3 rounded-2xl p-4">
        <div className="relative min-w-[200px] flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
          <input
            type="text"
            placeholder="Search title, company, or skill…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadJobs()}
            className="w-full rounded-full border border-border bg-ivory/60 py-2 pl-9 pr-4 text-sm"
          />
        </div>
        <select
          aria-label="Filter by work mode"
          value={workMode}
          onChange={(e) => setWorkMode(e.target.value)}
          className="rounded-full border border-border bg-cream px-3.5 py-2 text-xs font-medium"
        >
          <option value="">All Modes</option>
          <option value="remote">Remote</option>
          <option value="hybrid">Hybrid</option>
          <option value="onsite">Onsite</option>
        </select>
        <select
          aria-label="Sort jobs"
          value={sort}
          onChange={(e) => setSort(e.target.value)}
          className="rounded-full border border-border bg-cream px-3.5 py-2 text-xs font-medium"
        >
          <option value="newest">Newest</option>
          <option value="deadline">Deadline</option>
          <option value="relevance">Relevance</option>
        </select>
        <button
          type="button"
          onClick={loadJobs}
          className="cursor-pointer rounded-full bg-teal px-4 py-2 text-xs font-semibold text-cream"
        >
          Search
        </button>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {jobs.map((job) => (
          <article key={job.id} className="editorial-card flex flex-col justify-between rounded-3xl p-6">
            <div>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="font-heading text-xl text-espresso">{job.title}</h2>
                  <p className="text-xs font-medium text-teal">{job.company_name}</p>
                </div>
                <button
                  type="button"
                  aria-label={job.is_saved ? 'Remove bookmark' : 'Save job'}
                  onClick={() => handleToggleSave(job)}
                  className="cursor-pointer rounded-full p-2 text-muted hover:bg-beige/60 hover:text-espresso"
                >
                  {job.is_saved ? <BookmarkCheck className="h-4 w-4 text-terracotta" /> : <Bookmark className="h-4 w-4" />}
                </button>
              </div>
              <div className="mt-2 flex flex-wrap gap-3 text-xs text-muted">
                <span className="inline-flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5" />
                  {job.location ?? 'Flexible'} · {job.work_mode}
                </span>
                <span className="capitalize">{job.employment_type.replace('_', ' ')}</span>
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {job.required_skills.slice(0, 5).map((s) => (
                  <span key={s} className="rounded-full bg-ivory px-2.5 py-0.5 text-[11px] font-medium text-espresso">
                    {s}
                  </span>
                ))}
              </div>
              {job.match_preview?.match_indicator_percent !== null &&
                job.match_preview?.match_indicator_percent !== undefined && (
                  <p className="mt-3 rounded-xl bg-teal/5 px-3 py-2 text-xs text-teal">
                    Skill alignment indicator: <strong>{job.match_preview.match_indicator_percent}%</strong>
                    {job.match_preview.missing_required_skills.length > 0
                      ? ` · Missing: ${job.match_preview.missing_required_skills.slice(0, 3).join(', ')}`
                      : ' · Covers listed required skills'}
                  </p>
                )}
            </div>
            <div className="mt-5 flex items-center justify-between border-t border-border/70 pt-3">
              <span className="text-xs text-muted">
                {job.application_deadline ? `Due ${new Date(job.application_deadline).toLocaleDateString()}` : 'Open until filled'}
              </span>
              {job.has_applied ? (
                <span className="rounded-full bg-beige px-4 py-1.5 text-xs font-semibold text-espresso">
                  Applied
                </span>
              ) : (
                <button
                  type="button"
                  onClick={() => handleApply(job)}
                  className="cursor-pointer rounded-full bg-terracotta px-5 py-1.5 text-xs font-semibold text-cream hover:bg-terracotta-dark"
                >
                  Apply Now
                </button>
              )}
            </div>
          </article>
        ))}
        {jobs.length === 0 && (
          <div className="editorial-card rounded-3xl p-10 text-center md:col-span-2">
            <Briefcase className="mx-auto h-7 w-7 text-terracotta/70" />
            <p className="mt-2 text-sm text-muted">No published jobs match your current filters.</p>
          </div>
        )}
      </div>
    </div>
  )
}
