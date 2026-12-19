import { ArrowRight, Sparkles } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { intelligenceService } from '@/services/resume/intelligenceService'
import type { AnalysisHistoryItem } from '@/types/intelligence'

export default function ResumeImprover() {
  const [latest, setLatest] = useState<AnalysisHistoryItem | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    intelligenceService
      .getStudentHistory()
      .then((items) => {
        if (active && items.length > 0) setLatest(items[0])
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  if (loading) return <FullPageLoader message="Loading your latest resume feedback…" />

  return (
    <div className="editorial-panel animate-fade-in rounded-[2rem] p-8">
      <Sparkles className="h-7 w-7 text-terracotta" />
      <h1 className="mt-3 font-display text-3xl font-semibold text-espresso">Resume Improver</h1>
      {latest ? (
        <>
          <p className="mt-2 max-w-xl text-sm text-muted">
            Your most recent analysis for <strong className="text-espresso">{latest.job_title}</strong>{' '}
            ({latest.resume_filename}) includes interactive accept/reject improvement suggestions
            grounded strictly in your resume facts.
          </p>
          <Link
            to={`/student/analysis/${latest.id}`}
            className="mt-6 inline-flex items-center gap-2 rounded-full bg-terracotta px-6 py-3 text-sm font-semibold text-cream hover:bg-terracotta-dark"
          >
            Review Suggestions
            <ArrowRight className="h-4 w-4" />
          </Link>
        </>
      ) : (
        <>
          <p className="mt-2 max-w-xl text-sm text-muted">
            Run a resume analysis first to receive grounded bullet rewrites and formatting tips.
          </p>
          <Link
            to="/student/resume-analyzer"
            className="mt-6 inline-flex items-center gap-2 rounded-full bg-terracotta px-6 py-3 text-sm font-semibold text-cream"
          >
            Open Resume Analyzer
          </Link>
        </>
      )}
    </div>
  )
}
