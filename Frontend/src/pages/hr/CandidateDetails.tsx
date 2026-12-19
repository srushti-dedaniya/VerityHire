import { AlertCircle, ArrowLeft, Download, MessageSquareText } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import ScoreRing from '@/components/charts/ScoreRing'
import FullPageLoader from '@/components/common/FullPageLoader'
import { extractApiErrorMessage } from '@/services/api/client'
import { intelligenceService, triggerBlobDownload } from '@/services/resume/intelligenceService'
import { phaseCService } from '@/services/student/phaseCService'
import type { AnalysisDetail } from '@/types/intelligence'
import type { HRCandidateEvidence } from '@/types/phaseC'

export default function CandidateDetails() {
  const { batchId, candidateId } = useParams<{ batchId: string; candidateId: string }>()
  const [detail, setDetail] = useState<AnalysisDetail | null>(null)
  const [sharedEvidence, setSharedEvidence] = useState<HRCandidateEvidence | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!batchId || !candidateId) return
    let active = true
    Promise.all([
      intelligenceService.getCandidateDetail(batchId, candidateId),
      phaseCService.getHRCandidateEvidence(candidateId).catch(() => null),
    ])
      .then(([data, ev]) => {
        if (active) {
          setDetail(data)
          setSharedEvidence(ev)
        }
      })
      .catch((err) => {
        if (active) setError(extractApiErrorMessage(err, 'Could not load candidate report.'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [batchId, candidateId])

  const handleDownloadPdf = async () => {
    if (!detail) return
    const blob = await intelligenceService.downloadAnalysisPdf(detail.id)
    triggerBlobDownload(blob, `verityhire-candidate-${detail.id.slice(0, 8)}.pdf`)
  }

  if (loading) return <FullPageLoader message="Loading candidate evidence report…" />

  if (error || !detail) {
    return (
      <div className="editorial-card rounded-3xl p-8 text-center">
        <AlertCircle className="mx-auto h-8 w-8 text-danger" />
        <p className="mt-2 text-sm text-danger">{error ?? 'Candidate not found.'}</p>
        <Link to="/hr/candidate-ranking" className="mt-4 inline-block font-semibold text-teal underline">
          Back to Ranking
        </Link>
      </div>
    )
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            to={`/hr/batches/${batchId}/ranking`}
            className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.14em] text-muted hover:text-espresso"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Batch Ranking
          </Link>
          <h1 className="mt-2 font-display text-3xl font-semibold text-espresso">
            {detail.candidate_name}
          </h1>
          <p className="mt-1 text-sm text-muted">
            {detail.candidate_email ?? 'No email extracted'} · Role:{' '}
            <strong className="text-espresso">{detail.job_title}</strong>
          </p>
        </div>
        <button
          type="button"
          onClick={handleDownloadPdf}
          className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-teal px-5 py-2.5 text-sm font-semibold text-cream hover:bg-teal-dark"
        >
          <Download className="h-4 w-4" />
          Download Report PDF
        </button>
      </div>

      <section className="editorial-panel rounded-3xl p-7">
        <div className="grid gap-8 sm:grid-cols-3">
          <ScoreRing value={detail.match_score} label="Job Compatibility" tone="terracotta" />
          <ScoreRing value={detail.resume_quality_score} label="Resume Quality" tone="teal" />
          <ScoreRing value={detail.evidence_coverage_score} label="Evidence Coverage" tone="espresso" />
        </div>
      </section>

      <div className="grid gap-5 lg:grid-cols-2">
        <section className="editorial-card rounded-3xl p-6">
          <h2 className="font-heading text-xl text-teal">Strengths &amp; Gaps</h2>
          <ul className="mt-3 space-y-2 text-sm text-espresso">
            {detail.strengths.map((s, i) => (
              <li key={i} className="rounded-xl bg-teal/5 px-3.5 py-2">
                {s}
              </li>
            ))}
            {detail.weaknesses.map((w, i) => (
              <li key={`w-${i}`} className="rounded-xl bg-terracotta/5 px-3.5 py-2">
                {w}
              </li>
            ))}
          </ul>
        </section>

        <section className="editorial-card rounded-3xl p-6">
          <div className="flex items-center gap-2">
            <MessageSquareText className="h-5 w-5 text-terracotta" />
            <h2 className="font-heading text-xl text-espresso">Recommended Interview Topics</h2>
          </div>
          <ul className="mt-3 space-y-2 text-sm text-muted">
            {detail.interview_discussion_areas && detail.interview_discussion_areas.length > 0 ? (
              detail.interview_discussion_areas.map((topic, i) => (
                <li key={i} className="rounded-xl bg-ivory px-3.5 py-2 text-espresso">
                  {topic}
                </li>
              ))
            ) : (
              <li>Review practical depth across core matched project skills.</li>
            )}
          </ul>
        </section>
      </div>

      <section className="editorial-card rounded-3xl p-6">
        <h2 className="font-heading text-2xl text-espresso">Skill Evidence Proof</h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-ivory text-xs uppercase text-muted">
              <tr>
                <th className="px-4 py-2.5">Skill</th>
                <th className="px-4 py-2.5">Priority</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5">Section</th>
                <th className="px-4 py-2.5">Resume Evidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/70">
              {detail.skill_evidence.map((ev) => (
                <tr key={ev.id}>
                  <td className="px-4 py-2.5 font-semibold text-espresso">{ev.skill_name}</td>
                  <td className="px-4 py-2.5 text-xs uppercase text-muted">{ev.requirement_type}</td>
                  <td className="px-4 py-2.5 text-xs capitalize">
                    {ev.match_status.replace(/_/g, ' ')}
                  </td>
                  <td className="px-4 py-2.5 text-xs text-muted">{ev.resume_section ?? '—'}</td>
                  <td className="px-4 py-2.5 text-xs text-espresso">
                    {ev.evidence_text ? `“${ev.evidence_text}”` : 'Not found'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {sharedEvidence && (
        <section className="editorial-card rounded-3xl p-6">
          <h2 className="font-heading text-2xl text-teal">Candidate-Shared External Evidence</h2>
          <p className="mt-1 text-xs text-muted">{sharedEvidence.privacy_note}</p>
          <div className="mt-4 grid gap-4 md:grid-cols-3 text-sm">
            <div className="rounded-2xl bg-ivory/75 p-4">
              <p className="text-xs font-semibold uppercase text-muted">GitHub Repositories</p>
              <p className="mt-1 font-semibold text-espresso">
                {sharedEvidence.shared_github_evidence.length} shared
              </p>
              {sharedEvidence.shared_github_evidence.map((g, i) => (
                <p key={i} className="mt-1 text-xs text-teal">{g.repository_name}</p>
              ))}
            </div>
            <div className="rounded-2xl bg-ivory/75 p-4">
              <p className="text-xs font-semibold uppercase text-muted">Project URLs</p>
              <p className="mt-1 font-semibold text-espresso">
                {sharedEvidence.shared_project_evidence.length} shared
              </p>
              {sharedEvidence.shared_project_evidence.map((p, i) => (
                <p key={i} className="mt-1 truncate text-xs text-teal">{p.project_title ?? p.project_url}</p>
              ))}
            </div>
            <div className="rounded-2xl bg-ivory/75 p-4">
              <p className="text-xs font-semibold uppercase text-muted">Certificates</p>
              <p className="mt-1 font-semibold text-espresso">
                {sharedEvidence.shared_certificate_evidence.length} shared
              </p>
              {sharedEvidence.shared_certificate_evidence.map((c, i) => (
                <p key={i} className="mt-1 text-xs text-espresso">{c.certificate_name}</p>
              ))}
            </div>
          </div>
        </section>
      )}
    </div>
  )
}
