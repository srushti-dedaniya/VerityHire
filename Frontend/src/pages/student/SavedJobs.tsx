import { AlertCircle, Bookmark, CheckCircle2, MapPin } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseEService } from '@/services/phaseEService'

interface SavedJobItem {
  id: string
  title: string
  company_name: string
  location: string | null
  work_mode: string
  employment_type: string
  application_deadline: string | null
  has_applied: boolean
}

export default function SavedJobs() {
  const [jobs, setJobs] = useState<SavedJobItem[]>([])
  const [loading, setLoading] = useState(true)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = () => {
    setLoading(true)
    phaseEService
      .listSavedJobs()
      .then((res) => setJobs(res ?? []))
      .catch((err) => setError(extractApiErrorMessage(err, 'Could not load saved jobs.')))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    load()
  }, [])

  const handleRemove = async (jobId: string) => {
    await phaseEService.unsaveJob(jobId)
    setJobs((prev) => prev.filter((j) => j.id !== jobId))
  }

  const handleApply = async (job: SavedJobItem) => {
    setError(null)
    setMessage(null)
    try {
      const app = await phaseEService.applyToJob({ job_id: job.id })
      setMessage(`Applied to ${job.title} (Ref: ${app.reference_id}).`)
      setJobs((prev) => prev.map((j) => (j.id === job.id ? { ...j, has_applied: true } : j)))
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not apply to job.'))
    }
  }

  if (loading) return <FullPageLoader message="Loading your saved jobs…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="font-accent text-2xl text-terracotta">Bookmarks</p>
          <h1 className="font-display text-3xl font-semibold text-espresso">Saved Jobs</h1>
        </div>
        <Link
          to="/student/jobs"
          className="rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso hover:bg-beige/60"
        >
          Browse All Jobs
        </Link>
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

      {jobs.length === 0 ? (
        <div className="editorial-card rounded-3xl p-10 text-center">
          <Bookmark className="mx-auto h-7 w-7 text-terracotta/70" />
          <p className="mt-2 text-sm text-muted">You have not saved any jobs yet.</p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {jobs.map((job) => (
            <article key={job.id} className="editorial-card flex flex-col justify-between rounded-3xl p-6">
              <div>
                <h2 className="font-heading text-xl text-espresso">{job.title}</h2>
                <p className="text-xs font-medium text-teal">{job.company_name}</p>
                <p className="mt-2 inline-flex items-center gap-1 text-xs text-muted">
                  <MapPin className="h-3.5 w-3.5" />
                  {job.location ?? 'Flexible'} · {job.work_mode} · {job.employment_type.replace('_', ' ')}
                </p>
              </div>
              <div className="mt-4 flex items-center justify-between border-t border-border/70 pt-3">
                <button
                  type="button"
                  onClick={() => handleRemove(job.id)}
                  className="cursor-pointer text-xs font-semibold text-muted hover:text-danger"
                >
                  Remove
                </button>
                {job.has_applied ? (
                  <span className="rounded-full bg-beige px-4 py-1.5 text-xs font-semibold text-espresso">
                    Applied
                  </span>
                ) : (
                  <button
                    type="button"
                    onClick={() => handleApply(job)}
                    className="cursor-pointer rounded-full bg-terracotta px-4 py-1.5 text-xs font-semibold text-cream hover:bg-terracotta-dark"
                  >
                    Apply Now
                  </button>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
