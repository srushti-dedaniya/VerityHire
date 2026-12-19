import { AlertCircle, Archive, Briefcase, Copy, Pause, Play, Plus, Trash2, Users, XCircle } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseEService } from '@/services/phaseEService'

interface HRJob {
  id: string
  title: string
  company_name: string
  department: string | null
  location: string | null
  work_mode: string
  employment_type: string
  status: string
  application_count: number
  openings_count: number
  application_deadline: string | null
  created_at: string
}

const STATUS_BADGE: Record<string, string> = {
  published: 'bg-teal/15 text-teal',
  draft: 'bg-beige text-espresso',
  paused: 'bg-amber-100 text-amber-800',
  closed: 'bg-terracotta/15 text-terracotta',
  archived: 'bg-border/60 text-muted',
}

export default function JobManagement() {
  const [jobs, setJobs] = useState<HRJob[]>([])
  const [filter, setFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadJobs = (status?: string) => {
    setLoading(true)
    setError(null)
    phaseEService
      .listHRJobs(status || undefined)
      .then((res) => setJobs(res ?? []))
      .catch((err) => setError(extractApiErrorMessage(err, 'Could not load job postings.')))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadJobs(filter)
  }, [filter])

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
      loadJobs(filter)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Action could not be completed.'))
    }
  }

  if (loading && jobs.length === 0) return <FullPageLoader message="Loading your job postings…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-teal">
            Job Management
          </p>
          <h1 className="font-display text-3xl font-semibold text-espresso">Posted Jobs</h1>
          <p className="mt-1 text-sm text-muted">
            Manage drafts, live postings, duplicates, and jump directly into each job&apos;s Kanban
            pipeline.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/hr/ai-job-assistant"
            className="inline-flex items-center gap-1.5 rounded-full bg-terracotta px-4 py-2.5 text-xs font-semibold text-cream transition hover:bg-terracotta-dark"
          >
            AI Job Assistant
          </Link>
          <Link
            to="/hr/create-job"
            className="inline-flex items-center gap-1.5 rounded-full bg-teal px-5 py-2.5 text-xs font-semibold text-cream transition hover:bg-teal-dark"
          >
            <Plus className="h-4 w-4" />
            New Job Posting
          </Link>
        </div>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        {['', 'published', 'draft', 'paused', 'closed', 'archived'].map((st) => (
          <button
            key={st || 'all'}
            type="button"
            onClick={() => setFilter(st)}
            className={`cursor-pointer rounded-full px-4 py-1.5 text-xs font-semibold capitalize transition ${
              filter === st
                ? 'bg-teal text-cream'
                : 'border border-border bg-cream text-espresso hover:bg-beige/60'
            }`}
          >
            {st || 'All Jobs'}
          </button>
        ))}
      </div>

      {jobs.length === 0 ? (
        <div className="editorial-card rounded-3xl p-10 text-center">
          <Briefcase className="mx-auto h-7 w-7 text-teal/70" />
          <p className="mt-2 text-sm text-muted">No job postings found for this filter.</p>
          <Link
            to="/hr/create-job"
            className="mt-4 inline-flex items-center gap-1.5 rounded-full bg-terracotta px-5 py-2 text-xs font-semibold text-cream"
          >
            Create your first job
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {jobs.map((job) => (
            <article key={job.id} className="editorial-card rounded-3xl p-6">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="font-heading text-xl text-espresso">{job.title}</h2>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${
                        STATUS_BADGE[job.status] ?? 'bg-beige text-espresso'
                      }`}
                    >
                      {job.status}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-muted">
                    {job.company_name}
                    {job.department ? ` · ${job.department}` : ''}
                    {job.location ? ` · ${job.location}` : ''} · {job.work_mode} ·{' '}
                    {job.employment_type.replace('_', ' ')} · {job.openings_count} opening(s)
                  </p>
                  {job.application_deadline && (
                    <p className="mt-1 text-xs text-muted">
                      Deadline: {new Date(job.application_deadline).toLocaleDateString()}
                    </p>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    to={`/hr/jobs/${job.id}/pipeline`}
                    className="inline-flex items-center gap-1.5 rounded-full bg-teal px-4 py-1.5 text-xs font-semibold text-cream hover:bg-teal-dark"
                  >
                    <Users className="h-3.5 w-3.5" />
                    Pipeline ({job.application_count})
                  </Link>
                  {job.status !== 'published' && job.status !== 'archived' && (
                    <button
                      type="button"
                      onClick={() => runAction(() => phaseEService.publishJob(job.id))}
                      className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-teal/30 bg-teal/5 px-3 py-1.5 text-xs font-semibold text-teal hover:bg-teal/15"
                    >
                      <Play className="h-3 w-3" />
                      Publish
                    </button>
                  )}
                  {job.status === 'published' && (
                    <button
                      type="button"
                      onClick={() => runAction(() => phaseEService.pauseJob(job.id))}
                      className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-border bg-cream px-3 py-1.5 text-xs font-semibold text-espresso hover:bg-beige/60"
                    >
                      <Pause className="h-3 w-3" />
                      Pause
                    </button>
                  )}
                  {(job.status === 'published' || job.status === 'paused') && (
                    <button
                      type="button"
                      onClick={() => runAction(() => phaseEService.closeJob(job.id))}
                      className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-terracotta/30 bg-terracotta/5 px-3 py-1.5 text-xs font-semibold text-terracotta hover:bg-terracotta/15"
                    >
                      <XCircle className="h-3 w-3" />
                      Close
                    </button>
                  )}
                  {job.status !== 'archived' && (
                    <button
                      type="button"
                      onClick={() => runAction(() => phaseEService.archiveJob(job.id))}
                      className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-border bg-cream px-3 py-1.5 text-xs font-semibold text-muted hover:text-espresso"
                    >
                      <Archive className="h-3 w-3" />
                      Archive
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => runAction(() => phaseEService.duplicateJob(job.id))}
                    className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-border bg-cream px-3 py-1.5 text-xs font-semibold text-espresso hover:bg-beige/60"
                  >
                    <Copy className="h-3 w-3" />
                    Duplicate
                  </button>
                  {job.status === 'draft' && (
                    <button
                      type="button"
                      aria-label={`Delete ${job.title}`}
                      onClick={() => runAction(() => phaseEService.deleteJob(job.id))}
                      className="inline-flex cursor-pointer items-center rounded-full border border-border bg-cream p-1.5 text-danger hover:bg-danger/10"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
