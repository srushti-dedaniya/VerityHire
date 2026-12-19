import { ArrowRight, Download, ShieldCheck } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { intelligenceService, triggerBlobDownload } from '@/services/resume/intelligenceService'
import type { BatchSummary } from '@/types/intelligence'

export default function EvidenceReports() {
  const [batches, setBatches] = useState<BatchSummary[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    intelligenceService
      .listBatches()
      .then(setBatches)
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <FullPageLoader message="Loading screening evidence reports…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-teal">
            Evidence Archive
          </p>
          <h1 className="mt-1 font-display text-3xl font-semibold text-espresso">
            Screening Evidence Reports
          </h1>
          <p className="mt-1 text-sm text-muted">
            Resume-based skill evidence from Phase B. External GitHub and certificate verification
            will be added in Phase C.
          </p>
        </div>
        <Link
          to="/hr/batch-upload"
          className="rounded-full bg-teal px-5 py-2.5 text-sm font-semibold text-cream hover:bg-teal-dark"
        >
          New Screening Batch
        </Link>
      </div>

      {batches.length === 0 ? (
        <div className="editorial-card rounded-3xl p-10 text-center">
          <ShieldCheck className="mx-auto h-8 w-8 text-teal/70" />
          <p className="mt-2 text-sm text-muted">No screening reports generated yet.</p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {batches.map((b) => (
            <div key={b.id} className="editorial-card flex flex-col justify-between rounded-3xl p-6">
              <div>
                <span className="rounded-full bg-teal/10 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-teal">
                  {b.status}
                </span>
                <h2 className="mt-2 font-heading text-xl text-espresso">{b.title}</h2>
                <p className="mt-1 text-xs text-muted">
                  {b.processed_resumes} / {b.total_resumes} processed · {b.failed_resumes} failed
                </p>
              </div>
              <div className="mt-5 flex items-center gap-3">
                <Link
                  to={`/hr/batches/${b.id}/ranking`}
                  className="inline-flex items-center gap-1.5 rounded-full bg-teal px-4 py-2 text-xs font-semibold text-cream"
                >
                  Open Ranking
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
                <button
                  type="button"
                  onClick={async () => {
                    const blob = await intelligenceService.exportBatchCsv(b.id)
                    triggerBlobDownload(blob, `verityhire-screening-${b.id.slice(0, 8)}.csv`)
                  }}
                  className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso"
                >
                  <Download className="h-3.5 w-3.5" />
                  CSV
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
