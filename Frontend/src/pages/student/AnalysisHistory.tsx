import { ArrowRight, FileSearch } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { extractApiErrorMessage } from '@/services/api/client'
import { intelligenceService } from '@/services/resume/intelligenceService'
import type { AnalysisHistoryItem } from '@/types/intelligence'

export default function AnalysisHistory() {
  const [items, setItems] = useState<AnalysisHistoryItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    intelligenceService
      .getStudentHistory()
      .then((data) => {
        if (active) setItems(data)
      })
      .catch((err) => {
        if (active) setError(extractApiErrorMessage(err, 'Could not load analysis history.'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  if (loading) return <FullPageLoader message="Loading your past analyses…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-accent text-2xl text-terracotta">Archive</p>
          <h1 className="font-display text-3xl font-semibold text-espresso">Analysis History</h1>
          <p className="mt-1 text-sm text-muted">
            Revisit your previous resume-to-JD reports and track improvements over time.
          </p>
        </div>
        <Link
          to="/student/resume-analyzer"
          className="inline-flex items-center gap-2 rounded-full bg-terracotta px-5 py-2.5 text-sm font-semibold text-cream transition hover:bg-terracotta-dark"
        >
          <FileSearch className="h-4 w-4" />
          New Analysis
        </Link>
      </div>

      {error && <p className="text-sm text-danger">{error}</p>}

      {items.length === 0 ? (
        <div className="editorial-card rounded-3xl p-12 text-center">
          <FileSearch className="mx-auto h-8 w-8 text-terracotta/70" />
          <h2 className="mt-3 font-heading text-2xl text-espresso">No analyses yet</h2>
          <p className="mt-1 text-sm text-muted">
            Upload your resume and a job description to generate your first explainable report.
          </p>
          <Link
            to="/student/resume-analyzer"
            className="mt-5 inline-flex items-center gap-2 rounded-full bg-terracotta px-6 py-2.5 text-sm font-semibold text-cream"
          >
            Start Analyzing
          </Link>
        </div>
      ) : (
        <div className="editorial-card overflow-hidden rounded-3xl">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-ivory text-xs uppercase tracking-wider text-muted">
                <tr>
                  <th className="px-5 py-3.5">Target Role</th>
                  <th className="px-5 py-3.5">Resume</th>
                  <th className="px-5 py-3.5">Compatibility</th>
                  <th className="px-5 py-3.5">Quality</th>
                  <th className="px-5 py-3.5">Evidence</th>
                  <th className="px-5 py-3.5">Date</th>
                  <th className="px-5 py-3.5 text-right">Report</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/70">
                {items.map((item) => (
                  <tr key={item.id} className="hover:bg-ivory/40">
                    <td className="px-5 py-3.5 font-semibold text-espresso">{item.job_title}</td>
                    <td className="px-5 py-3.5 text-muted">{item.resume_filename}</td>
                    <td className="px-5 py-3.5 font-semibold text-terracotta">
                      {item.match_score.toFixed(1)}%
                    </td>
                    <td className="px-5 py-3.5 text-teal">{item.resume_quality_score.toFixed(1)}%</td>
                    <td className="px-5 py-3.5">{item.evidence_coverage_score.toFixed(1)}%</td>
                    <td className="px-5 py-3.5 text-xs text-muted">
                      {new Date(item.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <Link
                        to={`/student/analysis/${item.id}`}
                        className="inline-flex items-center gap-1 font-semibold text-teal hover:underline"
                      >
                        Open
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
