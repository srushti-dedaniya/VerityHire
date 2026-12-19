import {
  AlertCircle,
  ArrowLeft,
  Check,
  ChevronDown,
  ChevronUp,
  Download,
  ShieldAlert,
  X,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import ScoreRing from '@/components/charts/ScoreRing'
import FullPageLoader from '@/components/common/FullPageLoader'
import { extractApiErrorMessage } from '@/services/api/client'
import { intelligenceService, triggerBlobDownload } from '@/services/resume/intelligenceService'
import type { AnalysisDetail } from '@/types/intelligence'

const STATUS_BADGE: Record<string, { label: string; className: string }> = {
  supported: { label: 'Supported in Resume', className: 'bg-teal/10 text-teal' },
  mentioned: { label: 'Mentioned Only', className: 'bg-beige text-espresso' },
  external_verification_pending: {
    label: 'Pending Verification (Phase C)',
    className: 'bg-warning/10 text-warning',
  },
  not_found: { label: 'Not Found', className: 'bg-danger/10 text-danger' },
}

export default function ResumeAnalysisResult() {
  const { analysisId } = useParams<{ analysisId: string }>()
  const [analysis, setAnalysis] = useState<AnalysisDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [expandedSkill, setExpandedSkill] = useState<string | null>(null)
  const [downloading, setDownloading] = useState(false)

  useEffect(() => {
    if (!analysisId) return
    let active = true
    setLoading(true)
    intelligenceService
      .getAnalysisDetail(analysisId)
      .then((data) => {
        if (active) {
          setAnalysis(data)
          setError(null)
        }
      })
      .catch((err) => {
        if (active) setError(extractApiErrorMessage(err, 'Could not load analysis report.'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [analysisId])

  const handleDecision = async (suggestionId: string, decision: 'accepted' | 'rejected') => {
    if (!analysis) return
    try {
      const updated = await intelligenceService.decideSuggestion(analysis.id, suggestionId, decision)
      setAnalysis({ ...analysis, recommendations: updated.recommendations })
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to save suggestion decision.'))
    }
  }

  const handleDownload = async () => {
    if (!analysis) return
    setDownloading(true)
    try {
      const blob = await intelligenceService.downloadAnalysisPdf(analysis.id)
      triggerBlobDownload(blob, `verityhire-report-${analysis.id.slice(0, 8)}.pdf`)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not generate PDF report.'))
    } finally {
      setDownloading(false)
    }
  }

  if (loading) return <FullPageLoader message="Loading your analysis report…" />

  if (error || !analysis) {
    return (
      <div className="editorial-card rounded-3xl p-8 text-center">
        <AlertCircle className="mx-auto h-8 w-8 text-danger" />
        <p className="mt-3 text-sm text-danger">{error ?? 'Analysis report not found.'}</p>
        <Link
          to="/student/resume-analyzer"
          className="mt-4 inline-block rounded-full bg-terracotta px-5 py-2 text-sm font-semibold text-cream"
        >
          Back to Analyzer
        </Link>
      </div>
    )
  }

  const dimensions = analysis.score_breakdown.dimensions ?? {}
  const chartData = Object.entries(dimensions)
    .filter(([, d]) => d.applicable && d.score !== null)
    .map(([name, d]) => ({
      name: name.charAt(0).toUpperCase() + name.slice(1),
      score: d.score ?? 0,
    }))

  const matched = analysis.skill_evidence.filter((e) => e.match_status !== 'not_found')
  const missing = analysis.skill_evidence.filter((e) => e.match_status === 'not_found')

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            to="/student/history"
            className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.14em] text-muted hover:text-espresso"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Analysis History
          </Link>
          <h1 className="mt-2 font-display text-3xl font-semibold text-espresso sm:text-4xl">
            {analysis.job_title}
          </h1>
          <p className="mt-1 text-sm text-muted">
            Resume: <span className="font-medium text-espresso">{analysis.resume_filename}</span> ·
            Engine: <code className="rounded bg-beige/70 px-1.5 py-0.5 text-xs">{analysis.model_version}</code>
          </p>
        </div>
        <button
          type="button"
          disabled={downloading}
          onClick={handleDownload}
          className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-teal px-5 py-2.5 text-sm font-semibold text-cream transition hover:bg-teal-dark disabled:opacity-60"
        >
          <Download className="h-4 w-4" />
          {downloading ? 'Preparing PDF…' : 'Download PDF Report'}
        </button>
      </div>

      {analysis.processing_status === 'ocr_required' && (
        <div className="flex items-start gap-2.5 rounded-2xl border border-warning/35 bg-warning/10 px-4 py-3 text-sm text-espresso">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-warning" />
          <span>
            This document appears scanned or image-based with limited selectable text. Upload a
            text-selectable PDF/DOCX for complete analysis.
          </span>
        </div>
      )}

      {/* Three distinct editorial score rings */}
      <section className="editorial-panel rounded-[2rem] p-8">
        <div className="grid gap-8 sm:grid-cols-3">
          <ScoreRing
            value={analysis.match_score}
            label="Job Compatibility"
            sublabel="Alignment to JD requirements"
            tone="terracotta"
          />
          <ScoreRing
            value={analysis.resume_quality_score}
            label="Resume Quality"
            sublabel="Structure, formatting & clarity"
            tone="teal"
          />
          <ScoreRing
            value={analysis.evidence_coverage_score}
            label="Evidence Coverage"
            sublabel="Skills backed by project/role text"
            tone="espresso"
          />
        </div>
        <p className="mt-6 border-t border-border/80 pt-4 text-center text-xs text-muted">
          {analysis.score_breakdown.disclaimer ??
            'Job Compatibility measures text alignment to JD requirements. It is NOT a hiring probability or verified truth score.'}
        </p>
      </section>

      {/* Breakdown Chart + Strengths/Weaknesses */}
      <div className="grid gap-6 lg:grid-cols-12">
        <section className="editorial-card rounded-3xl p-6 lg:col-span-7">
          <h2 className="font-heading text-xl text-espresso">Dimension Breakdown</h2>
          <p className="mt-1 text-xs text-muted">
            Weights are dynamically normalized when a JD omits experience or education criteria.
          </p>
          <div className="mt-4 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 8, right: 12, left: -16, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5D5C1" />
                <XAxis dataKey="name" tick={{ fill: '#29251F', fontSize: 12 }} />
                <YAxis domain={[0, 100]} tick={{ fill: '#655B4E', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#FFFCF8',
                    borderColor: '#D8C7B2',
                    borderRadius: '14px',
                    color: '#29251F',
                  }}
                />
                <Bar dataKey="score" fill="#174D49" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-4 grid gap-2 text-xs sm:grid-cols-2">
            {Object.entries(dimensions).map(([name, info]) => (
              <div key={name} className="rounded-xl bg-ivory/75 px-3 py-2">
                <p className="font-semibold text-espresso">
                  {name.charAt(0).toUpperCase() + name.slice(1)}:{' '}
                  {info.applicable && info.score !== null ? `${info.score}%` : 'N/A'}
                  {info.applicable ? ` (${Math.round(info.effective_weight * 100)}% wt)` : ''}
                </p>
                <p className="mt-0.5 text-muted">{info.explanation}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="editorial-card flex flex-col gap-5 rounded-3xl p-6 lg:col-span-5">
          <div>
            <h2 className="font-heading text-xl text-teal">Key Strengths</h2>
            <ul className="mt-2.5 space-y-2 text-sm text-espresso">
              {analysis.strengths.length > 0 ? (
                analysis.strengths.map((s, i) => (
                  <li key={i} className="rounded-xl bg-teal/5 px-3.5 py-2">
                    {s}
                  </li>
                ))
              ) : (
                <li className="text-xs text-muted">No standout strengths detected yet.</li>
              )}
            </ul>
          </div>
          <div>
            <h2 className="font-heading text-xl text-terracotta">Areas to Strengthen</h2>
            <ul className="mt-2.5 space-y-2 text-sm text-espresso">
              {analysis.weaknesses.length > 0 ? (
                analysis.weaknesses.map((w, i) => (
                  <li key={i} className="rounded-xl bg-terracotta/5 px-3.5 py-2">
                    {w}
                  </li>
                ))
              ) : (
                <li className="text-xs text-muted">No critical gaps flagged.</li>
              )}
            </ul>
          </div>
        </section>
      </div>

      {/* Expandable Skill Evidence Matrix */}
      <section className="editorial-card rounded-3xl p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="font-heading text-2xl text-espresso">Explainable Skill Evidence</h2>
            <p className="mt-0.5 text-xs text-muted">
              Matched: {matched.length} · Missing: {missing.length}. Click any row to inspect exact
              resume proof and confidence.
            </p>
          </div>
        </div>

        <div className="mt-4 divide-y divide-border/80">
          {analysis.skill_evidence.map((ev) => {
            const badge = STATUS_BADGE[ev.match_status] ?? {
              label: ev.match_status,
              className: 'bg-beige text-espresso',
            }
            const isOpen = expandedSkill === ev.id
            return (
              <div key={ev.id} className="py-3">
                <button
                  type="button"
                  onClick={() => setExpandedSkill(isOpen ? null : ev.id)}
                  className="flex w-full cursor-pointer items-center justify-between gap-3 text-left"
                >
                  <div className="flex flex-wrap items-center gap-2.5">
                    <span className="text-sm font-semibold text-espresso">{ev.skill_name}</span>
                    <span className="rounded-full bg-ivory px-2.5 py-0.5 text-[11px] font-medium uppercase text-muted">
                      {ev.requirement_type}
                    </span>
                    <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${badge.className}`}>
                      {badge.label}
                    </span>
                  </div>
                  <div className="flex items-center gap-3 text-xs text-muted">
                    <span>+{ev.score_contribution.toFixed(1)} pts</span>
                    {isOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                  </div>
                </button>
                {isOpen && (
                  <div className="mt-2.5 rounded-2xl bg-ivory/80 p-4 text-xs leading-relaxed text-espresso">
                    <p>
                      <strong>Source Section:</strong> {ev.resume_section ?? 'Not present'} ·{' '}
                      <strong>Confidence:</strong> {Math.round(ev.confidence * 100)}%
                    </p>
                    <p className="mt-1.5">
                      <strong>Resume Proof:</strong>{' '}
                      {ev.evidence_text ? `“${ev.evidence_text}”` : 'No matching excerpt found.'}
                    </p>
                    {ev.explanation && <p className="mt-1.5 text-muted">{ev.explanation}</p>}
                  </div>
                )}
              </div>
            )
          })}
          {analysis.skill_evidence.length === 0 && (
            <p className="py-6 text-center text-sm text-muted">
              No recognized technical or soft skills were extracted from the JD text.
            </p>
          )}
        </div>
      </section>

      {/* Resume Formatting Issues */}
      <section className="editorial-card rounded-3xl p-6">
        <h2 className="font-heading text-2xl text-espresso">Formatting &amp; Structure Checks</h2>
        {analysis.score_breakdown.quality && (
          <div className="mt-3 flex flex-wrap gap-3 text-xs">
            <span className="rounded-full bg-ivory px-3 py-1">
              Formatting: <strong>{analysis.score_breakdown.quality.formatting_score}%</strong>
            </span>
            <span className="rounded-full bg-ivory px-3 py-1">
              Readability: <strong>{analysis.score_breakdown.quality.readability_score}%</strong>
            </span>
            <span className="rounded-full bg-ivory px-3 py-1">
              Structure: <strong>{analysis.score_breakdown.quality.structure_score}%</strong>
            </span>
            <span className="rounded-full bg-ivory px-3 py-1">
              Completeness: <strong>{analysis.score_breakdown.quality.completeness_score}%</strong>
            </span>
          </div>
        )}
        <div className="mt-4 space-y-2.5">
          {analysis.issues.length > 0 ? (
            analysis.issues.map((iss) => (
              <div key={iss.id} className="rounded-2xl border border-border bg-ivory/60 p-4 text-sm">
                <div className="flex items-center gap-2">
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                      iss.severity === 'high'
                        ? 'bg-danger/15 text-danger'
                        : iss.severity === 'medium'
                          ? 'bg-warning/15 text-warning'
                          : 'bg-beige text-espresso'
                    }`}
                  >
                    {iss.severity}
                  </span>
                  <span className="font-semibold text-espresso">{iss.description}</span>
                </div>
                <p className="mt-1.5 text-xs text-muted">{iss.suggested_improvement}</p>
              </div>
            ))
          ) : (
            <p className="text-sm text-muted">No significant formatting issues detected.</p>
          )}
        </div>
      </section>

      {/* Accept / Reject Improvement Suggestions */}
      <section className="editorial-card rounded-3xl p-6">
        <h2 className="font-heading text-2xl text-espresso">Grounded Improvement Suggestions</h2>
        <p className="mt-1 text-xs text-muted">
          Rewrites use only facts already present in your resume — never fabricated metrics or
          experience.
        </p>
        <div className="mt-4 space-y-4">
          {analysis.recommendations.map((rec) => (
            <div
              key={rec.id}
              className={`rounded-2xl border p-5 transition ${
                rec.status === 'accepted'
                  ? 'border-teal bg-teal/5'
                  : rec.status === 'rejected'
                    ? 'border-border bg-beige/30 opacity-75'
                    : 'border-border bg-cream'
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-terracotta">
                    {rec.section} · {rec.issue}
                  </span>
                  <p className="mt-1 text-sm font-medium text-espresso">
                    Current: <span className="text-muted">{rec.current_content}</span>
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleDecision(rec.id, 'accepted')}
                    className={`inline-flex cursor-pointer items-center gap-1 rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                      rec.status === 'accepted'
                        ? 'bg-teal text-cream'
                        : 'border border-border bg-cream text-teal hover:bg-teal/10'
                    }`}
                  >
                    <Check className="h-3.5 w-3.5" />
                    Accept
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDecision(rec.id, 'rejected')}
                    className={`inline-flex cursor-pointer items-center gap-1 rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                      rec.status === 'rejected'
                        ? 'bg-espresso text-cream'
                        : 'border border-border bg-cream text-muted hover:bg-beige/70'
                    }`}
                  >
                    <X className="h-3.5 w-3.5" />
                    Reject
                  </button>
                </div>
              </div>
              <p className="mt-2 text-xs text-muted">{rec.why_weak}</p>
              <p className="mt-2 text-xs text-espresso">
                <strong>Recommendation:</strong> {rec.recommendation}
              </p>
              <p className="mt-2 rounded-xl bg-ivory px-3.5 py-2 text-xs italic text-espresso">
                {rec.improved_example}
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
