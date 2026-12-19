import { AlertCircle, ArrowLeft, Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseEService } from '@/services/phaseEService'

interface PipelineApplication {
  id: string
  reference_id: string
  candidate_name: string
  candidate_email: string | null
  status: string
  applied_at: string
  assessment_status: string | null
  interview_status: string | null
  match_snapshot: {
    match_score?: number
    resume_quality_score?: number
    evidence_coverage_score?: number
  }
}

interface PipelineResponse {
  job: { id: string; title: string; company_name: string; status: string }
  stages: string[]
  total: number
  items: PipelineApplication[]
}

const STAGE_LABEL = (s: string) => s.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())

export default function RecruitmentPipeline() {
  const { jobId } = useParams<{ jobId: string }>()
  const [data, setData] = useState<PipelineResponse | null>(null)
  const [search, setSearch] = useState('')
  const [sort, setSort] = useState('newest')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [pendingMove, setPendingMove] = useState<{ appId: string; to: string; name: string } | null>(null)
  const [reason, setReason] = useState('')

  const loadPipeline = () => {
    if (!jobId) return
    setLoading(true)
    setError(null)
    phaseEService
      .listJobApplicationsHR(jobId, { search: search || undefined, sort })
      .then((res) => setData(res))
      .catch((err) => setError(extractApiErrorMessage(err, 'Could not load pipeline.')))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadPipeline()
  }, [jobId, sort])

  const executeMove = async (appId: string, newStatus: string, moveReason?: string) => {
    setError(null)
    try {
      await phaseEService.changeApplicationStage(appId, newStatus, moveReason)
      setPendingMove(null)
      setReason('')
      loadPipeline()
    } catch (err) {
      const msg = extractApiErrorMessage(err, 'Could not update stage.')
      if (msg.toLowerCase().includes('reason')) {
        const card = data?.items.find((i) => i.id === appId)
        setPendingMove({ appId, to: newStatus, name: card?.candidate_name ?? 'Candidate' })
      } else {
        setError(msg)
      }
    }
  }

  if (loading && !data) return <FullPageLoader message="Loading recruitment pipeline…" />

  const stages = data?.stages ?? []
  const items = data?.items ?? []

  return (
    <div className="animate-fade-in space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <Link to="/hr/jobs" className="inline-flex items-center gap-1 text-xs font-semibold text-teal hover:underline">
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Jobs
          </Link>
          <h1 className="mt-1 font-display text-3xl font-semibold text-espresso">
            {data?.job.title ?? 'Recruitment Pipeline'}
          </h1>
          <p className="text-sm text-muted">
            {data?.job.company_name} · {data?.total ?? 0} total applicant(s) across {stages.length} stages
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted" />
            <input
              type="text"
              placeholder="Search candidate or ref…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && loadPipeline()}
              className="rounded-full border border-border bg-cream py-1.5 pl-8 pr-3 text-xs"
            />
          </div>
          <select
            aria-label="Sort candidates"
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            className="rounded-full border border-border bg-cream px-3 py-1.5 text-xs font-medium"
          >
            <option value="newest">Newest First</option>
            <option value="match_score">Compatibility Score</option>
          </select>
          <button
            type="button"
            onClick={loadPipeline}
            className="cursor-pointer rounded-full bg-teal px-3.5 py-1.5 text-xs font-semibold text-cream"
          >
            Apply
          </button>
        </div>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {pendingMove && (
        <div className="editorial-card flex flex-wrap items-center gap-3 rounded-2xl border border-terracotta/40 bg-terracotta/5 p-4 text-sm">
          <span className="font-medium text-espresso">
            Reason required to move <strong>{pendingMove.name}</strong> to{' '}
            <strong>{STAGE_LABEL(pendingMove.to)}</strong>:
          </span>
          <input
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="Brief justification (min 5 chars)…"
            className="min-w-[240px] flex-1 rounded-full border border-border bg-cream px-3.5 py-1.5 text-xs"
          />
          <button
            type="button"
            onClick={() => executeMove(pendingMove.appId, pendingMove.to, reason)}
            className="cursor-pointer rounded-full bg-terracotta px-4 py-1.5 text-xs font-semibold text-cream"
          >
            Confirm Move
          </button>
          <button
            type="button"
            onClick={() => {
              setPendingMove(null)
              setReason('')
            }}
            className="cursor-pointer rounded-full border border-border bg-cream px-3 py-1.5 text-xs font-semibold text-espresso"
          >
            Cancel
          </button>
        </div>
      )}

      <div className="overflow-x-auto pb-4">
        <div className="flex min-w-max gap-4">
          {stages.map((stage) => {
            const col = items.filter((i) => i.status === stage)
            return (
              <section
                key={stage}
                className="flex w-72 shrink-0 flex-col rounded-2xl border border-border bg-cream/90 p-3"
              >
                <div className="mb-3 flex items-center justify-between border-b border-border/70 pb-2">
                  <h2 className="text-xs font-bold uppercase tracking-wider text-espresso">
                    {STAGE_LABEL(stage)}
                  </h2>
                  <span className="rounded-full bg-beige px-2 py-0.5 text-[11px] font-semibold text-espresso">
                    {col.length}
                  </span>
                </div>

                <div className="space-y-3">
                  {col.map((card) => (
                    <article
                      key={card.id}
                      className="rounded-xl border border-border bg-ivory/80 p-3.5 shadow-sm"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <Link
                          to={`/hr/applications/${card.id}`}
                          className="text-sm font-semibold text-teal hover:underline"
                        >
                          {card.candidate_name}
                        </Link>
                        <span className="text-[10px] font-semibold text-muted">
                          {card.reference_id}
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] text-muted">
                        Applied {new Date(card.applied_at).toLocaleDateString()}
                      </p>

                      {(card.match_snapshot.match_score !== undefined ||
                        card.match_snapshot.resume_quality_score !== undefined ||
                        card.match_snapshot.evidence_coverage_score !== undefined) && (
                        <div className="mt-2 grid grid-cols-3 gap-1 rounded-lg bg-cream p-1.5 text-center text-[10px]">
                          <div>
                            <p className="text-muted">Match</p>
                            <p className="font-bold text-teal">
                              {card.match_snapshot.match_score != null
                                ? `${Math.round(card.match_snapshot.match_score)}%`
                                : '—'}
                            </p>
                          </div>
                          <div>
                            <p className="text-muted">Quality</p>
                            <p className="font-bold text-espresso">
                              {card.match_snapshot.resume_quality_score != null
                                ? `${Math.round(card.match_snapshot.resume_quality_score)}%`
                                : '—'}
                            </p>
                          </div>
                          <div>
                            <p className="text-muted">Evidence</p>
                            <p className="font-bold text-terracotta">
                              {card.match_snapshot.evidence_coverage_score != null
                                ? `${Math.round(card.match_snapshot.evidence_coverage_score)}%`
                                : '—'}
                            </p>
                          </div>
                        </div>
                      )}

                      {(card.assessment_status || card.interview_status) && (
                        <div className="mt-2 flex flex-wrap gap-1.5 text-[10px]">
                          {card.assessment_status && (
                            <span className="rounded-full bg-teal/10 px-2 py-0.5 font-medium text-teal">
                              Assessment: {card.assessment_status}
                            </span>
                          )}
                          {card.interview_status && (
                            <span className="rounded-full bg-terracotta/10 px-2 py-0.5 font-medium text-terracotta">
                              Interview: {card.interview_status}
                            </span>
                          )}
                        </div>
                      )}

                      {stage !== 'withdrawn' && (
                        <select
                          aria-label={`Move ${card.candidate_name} to stage`}
                          value={card.status}
                          onChange={(e) => {
                            const next = e.target.value
                            if (next !== card.status) executeMove(card.id, next)
                          }}
                          className="mt-3 w-full rounded-lg border border-border bg-cream px-2 py-1 text-[11px] font-medium text-espresso"
                        >
                          {stages
                            .filter((s) => s !== 'withdrawn')
                            .map((s) => (
                              <option key={s} value={s}>
                                {STAGE_LABEL(s)}
                              </option>
                            ))}
                        </select>
                      )}
                    </article>
                  ))}
                  {col.length === 0 && (
                    <p className="py-4 text-center text-[11px] text-muted">No candidates</p>
                  )}
                </div>
              </section>
            )
          })}
        </div>
      </div>
    </div>
  )
}
