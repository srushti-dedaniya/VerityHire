import { AlertCircle, ArrowLeft, CheckCircle2, FileText, Gift, StickyNote } from 'lucide-react'
import { type FormEvent, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseEService } from '@/services/phaseEService'

interface AppDetail {
  id: string
  reference_id: string
  job_id: string
  job_title: string
  company_name: string
  candidate_id: string
  candidate_name: string
  candidate_email: string | null
  resume_filename: string | null
  analysis_id: string | null
  assessment_assignment_id: string | null
  assessment_status: string | null
  interview_id: string | null
  interview_status: string | null
  status: string
  cover_note: string | null
  match_snapshot: {
    match_score?: number
    resume_quality_score?: number
    evidence_coverage_score?: number
  }
  applied_at: string
  history: Array<{
    id: string
    previous_status: string | null
    new_status: string
    reason: string | null
    is_backward_move: boolean
    created_at: string
  }>
  notes?: Array<{ id: string; note_text: string; created_at: string }>
}

const STAGES = [
  'applied',
  'under_review',
  'shortlisted',
  'assessment_pending',
  'assessment_completed',
  'interview_scheduled',
  'interview_completed',
  'selected',
  'rejected',
]

export default function ApplicationReview() {
  const { applicationId } = useParams<{ applicationId: string }>()
  const [app, setApp] = useState<AppDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)

  const [newStage, setNewStage] = useState('')
  const [stageReason, setStageReason] = useState('')
  const [noteText, setNoteText] = useState('')
  const [assignmentId, setAssignmentId] = useState('')
  const [interviewId, setInterviewId] = useState('')

  const [offerComp, setOfferComp] = useState('')
  const [offerJoinDate, setOfferJoinDate] = useState('')
  const [offerExpiry, setOfferExpiry] = useState('')
  const [offerNotes, setOfferNotes] = useState('')

  const load = () => {
    if (!applicationId) return
    setLoading(true)
    phaseEService
      .getApplicationHR(applicationId)
      .then((res) => {
        setApp(res)
        setNewStage(res.status)
      })
      .catch((err) => setError(extractApiErrorMessage(err, 'Could not load application.')))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    load()
  }, [applicationId])

  const handleStageUpdate = async (e: FormEvent) => {
    e.preventDefault()
    if (!app || newStage === app.status) return
    setError(null)
    setMessage(null)
    try {
      const updated = await phaseEService.changeApplicationStage(app.id, newStage, stageReason || undefined)
      setApp(updated)
      setStageReason('')
      setMessage(`Moved candidate to ${newStage.replace(/_/g, ' ')}.`)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not update stage.'))
    }
  }

  const handleAddNote = async (e: FormEvent) => {
    e.preventDefault()
    if (!app || !noteText.trim()) return
    setError(null)
    try {
      await phaseEService.addApplicationNote(app.id, noteText.trim())
      setNoteText('')
      load()
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not save note.'))
    }
  }

  const handleLinkAssessment = async () => {
    if (!app || !assignmentId.trim()) return
    setError(null)
    setMessage(null)
    try {
      const updated = await phaseEService.linkAssessment(app.id, assignmentId.trim())
      setApp(updated)
      setAssignmentId('')
      setMessage('Linked coding assessment assignment and notified candidate.')
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not link assessment assignment.'))
    }
  }

  const handleLinkInterview = async () => {
    if (!app || !interviewId.trim()) return
    setError(null)
    setMessage(null)
    try {
      const updated = await phaseEService.linkInterview(app.id, interviewId.trim())
      setApp(updated)
      setInterviewId('')
      setMessage('Linked scheduled interview and notified candidate.')
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not link interview.'))
    }
  }

  const handleCreateOffer = async (e: FormEvent) => {
    e.preventDefault()
    if (!app) return
    setError(null)
    setMessage(null)
    try {
      await phaseEService.createOffer(app.id, {
        job_title: app.job_title,
        compensation_text: offerComp || undefined,
        joining_date: offerJoinDate ? new Date(offerJoinDate).toISOString() : undefined,
        expires_at: offerExpiry ? new Date(offerExpiry).toISOString() : undefined,
        offer_notes: offerNotes || undefined,
        send_immediately: true,
      })
      setOfferComp('')
      setOfferJoinDate('')
      setOfferExpiry('')
      setOfferNotes('')
      setMessage('Offer created and sent to the candidate.')
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not issue offer.'))
    }
  }

  if (loading && !app) return <FullPageLoader message="Loading application review…" />
  if (!app) return <div className="p-6 text-sm text-danger">{error ?? 'Application not found.'}</div>

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <Link
            to={`/hr/jobs/${app.job_id}/pipeline`}
            className="inline-flex items-center gap-1 text-xs font-semibold text-teal hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Pipeline
          </Link>
          <h1 className="mt-1 font-display text-3xl font-semibold text-espresso">
            {app.candidate_name}
          </h1>
          <p className="text-sm text-muted">
            {app.reference_id} · {app.job_title} ({app.company_name}) · {app.candidate_email}
          </p>
        </div>
        <span className="rounded-full bg-teal/15 px-4 py-1.5 text-xs font-bold capitalize text-teal">
          {app.status.replace(/_/g, ' ')}
        </span>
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

      <div className="grid gap-5 lg:grid-cols-3">
        <div className="space-y-5 lg:col-span-2">
          <section className="editorial-card rounded-3xl p-6">
            <h2 className="flex items-center gap-2 font-heading text-xl text-espresso">
              <FileText className="h-4 w-4 text-teal" />
              Resume &amp; Evidence Summary
            </h2>
            <p className="mt-1 text-xs text-muted">
              Resume: {app.resume_filename ?? 'No resume attached'} · Applied{' '}
              {new Date(app.applied_at).toLocaleString()}
            </p>
            <div className="mt-4 grid grid-cols-3 gap-3 text-center">
              <div className="rounded-2xl bg-ivory p-3">
                <p className="text-[11px] uppercase tracking-wider text-muted">Compatibility</p>
                <p className="mt-1 font-display text-2xl font-semibold text-teal">
                  {app.match_snapshot.match_score != null
                    ? `${Math.round(app.match_snapshot.match_score)}%`
                    : '—'}
                </p>
              </div>
              <div className="rounded-2xl bg-ivory p-3">
                <p className="text-[11px] uppercase tracking-wider text-muted">Resume Quality</p>
                <p className="mt-1 font-display text-2xl font-semibold text-espresso">
                  {app.match_snapshot.resume_quality_score != null
                    ? `${Math.round(app.match_snapshot.resume_quality_score)}%`
                    : '—'}
                </p>
              </div>
              <div className="rounded-2xl bg-ivory p-3">
                <p className="text-[11px] uppercase tracking-wider text-muted">Evidence Coverage</p>
                <p className="mt-1 font-display text-2xl font-semibold text-terracotta">
                  {app.match_snapshot.evidence_coverage_score != null
                    ? `${Math.round(app.match_snapshot.evidence_coverage_score)}%`
                    : '—'}
                </p>
              </div>
            </div>
            {app.cover_note && (
              <div className="mt-4 rounded-2xl border border-border/70 bg-ivory/70 p-4 text-sm text-espresso">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-muted">
                  Candidate Cover Note
                </p>
                <p className="mt-1 whitespace-pre-wrap">{app.cover_note}</p>
              </div>
            )}
            <div className="mt-4 flex flex-wrap gap-2">
              <Link
                to={`/hr/candidates/${app.candidate_id}`}
                className="rounded-full border border-border bg-cream px-3.5 py-1.5 text-xs font-semibold text-espresso hover:bg-beige/60"
              >
                Open Candidate Profile &amp; Evidence
              </Link>
              <Link
                to="/hr/assessment-builder"
                className="rounded-full border border-teal/30 bg-teal/5 px-3.5 py-1.5 text-xs font-semibold text-teal"
              >
                Assessment Builder
              </Link>
              <Link
                to="/hr/interviews"
                className="rounded-full border border-terracotta/30 bg-terracotta/5 px-3.5 py-1.5 text-xs font-semibold text-terracotta"
              >
                Interview Scheduler
              </Link>
            </div>
          </section>

          <section className="editorial-card rounded-3xl p-6">
            <h2 className="font-heading text-xl text-espresso">Phase D Integrations</h2>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <div className="rounded-2xl bg-ivory/70 p-4">
                <p className="text-xs font-semibold text-espresso">Coding Assessment</p>
                <p className="mt-1 text-xs text-muted">
                  Status: <strong>{app.assessment_status ?? 'Not linked'}</strong>
                </p>
                <div className="mt-2 flex gap-2">
                  <input
                    value={assignmentId}
                    onChange={(e) => setAssignmentId(e.target.value)}
                    placeholder="Assignment UUID…"
                    className="min-w-0 flex-1 rounded-lg border border-border bg-cream px-2.5 py-1.5 text-xs"
                  />
                  <button
                    type="button"
                    onClick={handleLinkAssessment}
                    className="cursor-pointer rounded-lg bg-teal px-3 py-1.5 text-xs font-semibold text-cream"
                  >
                    Link
                  </button>
                </div>
              </div>
              <div className="rounded-2xl bg-ivory/70 p-4">
                <p className="text-xs font-semibold text-espresso">Scheduled Interview</p>
                <p className="mt-1 text-xs text-muted">
                  Status: <strong>{app.interview_status ?? 'Not linked'}</strong>
                </p>
                <div className="mt-2 flex gap-2">
                  <input
                    value={interviewId}
                    onChange={(e) => setInterviewId(e.target.value)}
                    placeholder="Interview UUID…"
                    className="min-w-0 flex-1 rounded-lg border border-border bg-cream px-2.5 py-1.5 text-xs"
                  />
                  <button
                    type="button"
                    onClick={handleLinkInterview}
                    className="cursor-pointer rounded-lg bg-terracotta px-3 py-1.5 text-xs font-semibold text-cream"
                  >
                    Link
                  </button>
                </div>
              </div>
            </div>
          </section>

          <section className="editorial-card rounded-3xl p-6">
            <h2 className="flex items-center gap-2 font-heading text-xl text-espresso">
              <StickyNote className="h-4 w-4 text-terracotta" />
              Internal HR Notes
            </h2>
            <form onSubmit={handleAddNote} className="mt-3 flex gap-2">
              <input
                value={noteText}
                onChange={(e) => setNoteText(e.target.value)}
                placeholder="Add structured review note (visible to HR only)…"
                className="flex-1 rounded-full border border-border bg-ivory/60 px-4 py-2 text-xs"
              />
              <button
                type="submit"
                className="cursor-pointer rounded-full bg-teal px-4 py-2 text-xs font-semibold text-cream"
              >
                Save Note
              </button>
            </form>
            <ul className="mt-4 space-y-2">
              {(app.notes ?? []).map((n) => (
                <li key={n.id} className="rounded-xl bg-ivory p-3 text-xs text-espresso">
                  <p>{n.note_text}</p>
                  <p className="mt-1 text-[10px] text-muted">
                    {new Date(n.created_at).toLocaleString()}
                  </p>
                </li>
              ))}
              {(app.notes ?? []).length === 0 && (
                <p className="text-xs text-muted">No internal notes recorded yet.</p>
              )}
            </ul>
          </section>
        </div>

        <div className="space-y-5">
          <section className="editorial-card rounded-3xl p-6">
            <h2 className="font-heading text-lg text-espresso">Update Pipeline Stage</h2>
            <form onSubmit={handleStageUpdate} className="mt-3 space-y-3">
              <select
                value={newStage}
                onChange={(e) => setNewStage(e.target.value)}
                disabled={app.status === 'withdrawn'}
                className="w-full rounded-xl border border-border bg-cream px-3 py-2 text-xs font-medium"
              >
                {STAGES.map((s) => (
                  <option key={s} value={s}>
                    {s.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())}
                  </option>
                ))}
              </select>
              <textarea
                rows={2}
                value={stageReason}
                onChange={(e) => setStageReason(e.target.value)}
                placeholder="Reason / note (required for backward moves)…"
                className="w-full rounded-xl border border-border bg-ivory/60 px-3 py-2 text-xs"
              />
              <button
                type="submit"
                disabled={app.status === 'withdrawn' || newStage === app.status}
                className="w-full cursor-pointer rounded-full bg-teal py-2 text-xs font-semibold text-cream disabled:opacity-50"
              >
                Move Candidate
              </button>
            </form>
          </section>

          <section className="editorial-card rounded-3xl p-6">
            <h2 className="flex items-center gap-2 font-heading text-lg text-espresso">
              <Gift className="h-4 w-4 text-terracotta" />
              Issue Offer
            </h2>
            <form onSubmit={handleCreateOffer} className="mt-3 space-y-2.5 text-xs">
              <input
                value={offerComp}
                onChange={(e) => setOfferComp(e.target.value)}
                placeholder="Compensation (e.g. INR 10 LPA)"
                className="w-full rounded-xl border border-border bg-ivory/60 px-3 py-2"
              />
              <label className="block space-y-1 text-muted">
                <span>Joining Date</span>
                <input
                  type="date"
                  value={offerJoinDate}
                  onChange={(e) => setOfferJoinDate(e.target.value)}
                  className="w-full rounded-xl border border-border bg-ivory/60 px-3 py-1.5 text-espresso"
                />
              </label>
              <label className="block space-y-1 text-muted">
                <span>Offer Expiry Date</span>
                <input
                  type="date"
                  value={offerExpiry}
                  onChange={(e) => setOfferExpiry(e.target.value)}
                  className="w-full rounded-xl border border-border bg-ivory/60 px-3 py-1.5 text-espresso"
                />
              </label>
              <textarea
                rows={2}
                value={offerNotes}
                onChange={(e) => setOfferNotes(e.target.value)}
                placeholder="Offer notes or welcome message…"
                className="w-full rounded-xl border border-border bg-ivory/60 px-3 py-2"
              />
              <button
                type="submit"
                className="w-full cursor-pointer rounded-full bg-terracotta py-2 font-semibold text-cream hover:bg-terracotta-dark"
              >
                Send Offer
              </button>
            </form>
          </section>

          <section className="editorial-card rounded-3xl p-6">
            <h2 className="font-heading text-lg text-espresso">Audit Status History</h2>
            <ul className="mt-3 space-y-2 text-xs">
              {app.history.map((h) => (
                <li key={h.id} className="border-l-2 border-teal/40 pl-3">
                  <p className="font-semibold capitalize text-espresso">
                    {h.new_status.replace(/_/g, ' ')}
                    {h.is_backward_move ? ' (reverted)' : ''}
                  </p>
                  <p className="text-[10px] text-muted">{new Date(h.created_at).toLocaleString()}</p>
                  {h.reason && <p className="mt-0.5 text-muted">{h.reason}</p>}
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </div>
  )
}
