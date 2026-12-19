import { ArrowLeft } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import FullPageLoader from '@/components/common/FullPageLoader'
import { extractApiErrorMessage } from '@/services/api/client'
import { intelligenceService } from '@/services/resume/intelligenceService'
import type { CandidateRow } from '@/types/intelligence'

const CHART_COLORS = ['#174D49', '#A95635', '#29251F', '#8C6D46']

export default function CandidateComparison() {
  const { batchId } = useParams<{ batchId: string }>()
  const [searchParams] = useSearchParams()
  const ids = (searchParams.get('ids') ?? '').split(',').filter(Boolean)
  const [candidates, setCandidates] = useState<CandidateRow[]>([])
  const [disclaimer, setDisclaimer] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!batchId || ids.length < 2) {
      setLoading(false)
      return
    }
    intelligenceService
      .compareCandidates(batchId, ids)
      .then((res) => {
        setCandidates(res.candidates)
        setDisclaimer(res.disclaimer)
      })
      .catch((err) => setError(extractApiErrorMessage(err, 'Comparison could not be loaded.')))
      .finally(() => setLoading(false))
  }, [batchId, searchParams])

  if (loading) return <FullPageLoader message="Preparing candidate comparison…" />

  if (!batchId || ids.length < 2) {
    return (
      <div className="editorial-card rounded-3xl p-10 text-center">
        <h1 className="font-display text-3xl font-semibold text-espresso">Compare Candidates</h1>
        <p className="mt-2 text-sm text-muted">
          Select 2 to 4 candidates from the Candidate Ranking table to compare them side-by-side.
        </p>
        <Link
          to="/hr/candidate-ranking"
          className="mt-5 inline-block rounded-full bg-teal px-6 py-2.5 text-sm font-semibold text-cream"
        >
          Go to Ranking
        </Link>
      </div>
    )
  }

  const metrics = [
    { key: 'Match', getter: (c: CandidateRow) => c.match_score },
    { key: 'Quality', getter: (c: CandidateRow) => c.resume_quality_score },
    { key: 'Evidence', getter: (c: CandidateRow) => c.evidence_coverage_score },
    { key: 'Skills', getter: (c: CandidateRow) => c.skills_score ?? 0 },
  ]
  const chartData = metrics.map((m) => {
    const entry: Record<string, string | number> = { metric: m.key }
    candidates.forEach((c) => {
      entry[c.candidate_name] = m.getter(c)
    })
    return entry
  })

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <Link
          to={`/hr/batches/${batchId}/ranking`}
          className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.14em] text-muted hover:text-espresso"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Ranking
        </Link>
        <h1 className="mt-2 font-display text-3xl font-semibold text-espresso">
          Side-by-Side Candidate Comparison
        </h1>
        {disclaimer && <p className="mt-1 text-xs text-muted">{disclaimer}</p>}
      </div>

      {error && <p className="text-sm text-danger">{error}</p>}

      {candidates.length > 0 && (
        <>
          <section className="editorial-card rounded-3xl p-6">
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5D5C1" />
                  <XAxis dataKey="metric" tick={{ fill: '#29251F', fontSize: 12 }} />
                  <YAxis domain={[0, 100]} tick={{ fill: '#655B4E', fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#FFFCF8',
                      borderColor: '#D8C7B2',
                      borderRadius: '14px',
                    }}
                  />
                  <Legend />
                  {candidates.map((c, idx) => (
                    <Bar
                      key={c.candidate_id}
                      dataKey={c.candidate_name}
                      fill={CHART_COLORS[idx % CHART_COLORS.length]}
                      radius={[6, 6, 0, 0]}
                    />
                  ))}
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>

          <section className="editorial-card overflow-x-auto rounded-3xl">
            <table className="w-full text-left text-sm">
              <thead className="bg-teal text-xs uppercase text-cream">
                <tr>
                  <th className="px-5 py-3">Signal</th>
                  {candidates.map((c) => (
                    <th key={c.candidate_id} className="px-5 py-3">
                      {c.candidate_name}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-border/70">
                <tr>
                  <td className="px-5 py-3 font-medium">Job Compatibility</td>
                  {candidates.map((c) => (
                    <td key={c.candidate_id} className="px-5 py-3 font-bold text-terracotta">
                      {c.match_score.toFixed(1)}%
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="px-5 py-3 font-medium">Mandatory Skills Covered</td>
                  {candidates.map((c) => (
                    <td key={c.candidate_id} className="px-5 py-3">
                      {c.mandatory_matched} / {c.mandatory_total}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="px-5 py-3 font-medium">Evidence Coverage</td>
                  {candidates.map((c) => (
                    <td key={c.candidate_id} className="px-5 py-3">
                      {c.evidence_coverage_score.toFixed(1)}%
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="px-5 py-3 font-medium">Matched Skills</td>
                  {candidates.map((c) => (
                    <td key={c.candidate_id} className="px-5 py-3 text-xs text-muted">
                      {c.matched_skills.join(', ') || 'None'}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="px-5 py-3 font-medium">Missing Mandatory</td>
                  {candidates.map((c) => (
                    <td key={c.candidate_id} className="px-5 py-3 text-xs text-danger">
                      {c.missing_mandatory_skills.join(', ') || 'None'}
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </section>
        </>
      )}
    </div>
  )
}
