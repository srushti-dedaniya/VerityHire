import { ArrowRight, Download, GitCompare, Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { extractApiErrorMessage } from '@/services/api/client'
import { intelligenceService, triggerBlobDownload } from '@/services/resume/intelligenceService'
import type { BatchResultsResponse, BatchSummary } from '@/types/intelligence'

export default function CandidateRanking() {
  const { batchId: routeBatchId } = useParams<{ batchId: string }>()
  const navigate = useNavigate()
  const [batches, setBatches] = useState<BatchSummary[]>([])
  const [activeBatchId, setActiveBatchId] = useState<string>(routeBatchId ?? '')
  const [results, setResults] = useState<BatchResultsResponse | null>(null)
  const [search, setSearch] = useState('')
  const [sort, setSort] = useState<'highest' | 'lowest' | 'skills' | 'experience'>('highest')
  const [filterBy, setFilterBy] = useState<
    'all' | 'strong_skills' | 'missing_mandatory' | 'completed' | 'failed'
  >('all')
  const [page, setPage] = useState(1)
  const [selectedIds, setSelectedIds] = useState<string[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    intelligenceService
      .listBatches()
      .then((list) => {
        setBatches(list)
        if (!routeBatchId && list.length > 0) {
          setActiveBatchId(list[0].id)
        }
      })
      .catch((err) => setError(extractApiErrorMessage(err, 'Could not load screening batches.')))
      .finally(() => {
        if (!routeBatchId) setLoading(false)
      })
  }, [routeBatchId])

  useEffect(() => {
    if (!activeBatchId) return
    let active = true
    setLoading(true)
    intelligenceService
      .getBatchResults(activeBatchId, {
        search: search || undefined,
        sort,
        filter_by: filterBy,
        page,
        page_size: 20,
      })
      .then((data) => {
        if (active) {
          setResults(data)
          setError(null)
        }
      })
      .catch((err) => {
        if (active) setError(extractApiErrorMessage(err, 'Could not load candidate rankings.'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [activeBatchId, search, sort, filterBy, page])

  const toggleSelect = (cid: string) => {
    setSelectedIds((prev) =>
      prev.includes(cid) ? prev.filter((id) => id !== cid) : prev.length < 4 ? [...prev, cid] : prev,
    )
  }

  const handleExport = async () => {
    if (!activeBatchId) return
    try {
      const blob = await intelligenceService.exportBatchCsv(activeBatchId)
      triggerBlobDownload(blob, `verityhire-screening-${activeBatchId.slice(0, 8)}.csv`)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'CSV export failed.'))
    }
  }

  if (loading && !results) return <FullPageLoader message="Loading candidate rankings…" />

  if (!activeBatchId && batches.length === 0) {
    return (
      <div className="editorial-card rounded-3xl p-12 text-center">
        <h1 className="font-display text-3xl font-semibold text-espresso">No Screening Batches Yet</h1>
        <p className="mt-2 text-sm text-muted">
          Create a batch screening session to upload and rank candidate resumes transparently.
        </p>
        <Link
          to="/hr/batch-upload"
          className="mt-5 inline-flex items-center gap-2 rounded-full bg-teal px-6 py-2.5 text-sm font-semibold text-cream"
        >
          New Screening Batch
        </Link>
      </div>
    )
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-teal">
            Candidate Ranking
          </p>
          <h1 className="mt-1 font-display text-3xl font-semibold text-espresso">
            {results?.batch.job_title || 'Screening Results'}
          </h1>
          <p className="mt-1 text-xs text-muted">
            Scores support human recruiter review — candidates are never automatically rejected.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          {selectedIds.length >= 2 && (
            <button
              type="button"
              onClick={() =>
                navigate(`/hr/batches/${activeBatchId}/compare?ids=${selectedIds.join(',')}`)
              }
              className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-terracotta px-4 py-2 text-xs font-semibold text-cream hover:bg-terracotta-dark"
            >
              <GitCompare className="h-4 w-4" />
              Compare ({selectedIds.length})
            </button>
          )}
          <button
            type="button"
            onClick={handleExport}
            className="inline-flex cursor-pointer items-center gap-2 rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso hover:bg-beige/60"
          >
            <Download className="h-4 w-4" />
            Export CSV
          </button>
        </div>
      </div>

      {batches.length > 1 && (
        <div className="flex items-center gap-3 text-sm">
          <label htmlFor="batch-select" className="text-xs font-semibold uppercase text-muted">
            Batch:
          </label>
          <select
            id="batch-select"
            value={activeBatchId}
            onChange={(e) => {
              setActiveBatchId(e.target.value)
              setSelectedIds([])
              setPage(1)
            }}
            className="rounded-full border border-border bg-cream px-4 py-1.5 text-sm text-espresso"
          >
            {batches.map((b) => (
              <option key={b.id} value={b.id}>
                {b.title} ({b.total_resumes} resumes)
              </option>
            ))}
          </select>
        </div>
      )}

      {error && <p className="text-sm text-danger">{error}</p>}

      {/* Batch KPI Strip */}
      {results && (
        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {[
            { label: 'Uploaded', value: results.batch.total_resumes },
            { label: 'Processed', value: results.batch.processed_resumes },
            { label: 'Failed', value: results.batch.failed_resumes },
            { label: 'Highest Match', value: `${(results.batch.highest_score ?? 0).toFixed(1)}%` },
            { label: 'Average Match', value: `${(results.batch.average_score ?? 0).toFixed(1)}%` },
          ].map((k) => (
            <div key={k.label} className="editorial-card rounded-2xl border-l-4 border-l-teal p-4">
              <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-muted">
                {k.label}
              </p>
              <p className="mt-1 font-display text-2xl font-semibold text-espresso">{k.value}</p>
            </div>
          ))}
        </section>
      )}

      {/* Search / Filter / Sort Controls */}
      <div className="editorial-card flex flex-wrap items-center justify-between gap-3 rounded-2xl p-4">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
          <input
            type="text"
            placeholder="Search candidate name or email…"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
            className="w-full rounded-full border border-border bg-ivory/60 py-2 pl-9 pr-4 text-sm text-espresso focus:border-teal focus:outline-none"
          />
        </div>
        <div className="flex flex-wrap gap-2">
          <select
            aria-label="Filter candidates"
            value={filterBy}
            onChange={(e) => {
              setFilterBy(e.target.value as typeof filterBy)
              setPage(1)
            }}
            className="rounded-full border border-border bg-cream px-3.5 py-2 text-xs font-medium text-espresso"
          >
            <option value="all">All Statuses</option>
            <option value="strong_skills">Strong Skill Match (≥70%)</option>
            <option value="missing_mandatory">Missing Mandatory Skills</option>
            <option value="completed">Completed</option>
            <option value="failed">Failed</option>
          </select>
          <select
            aria-label="Sort candidates"
            value={sort}
            onChange={(e) => setSort(e.target.value as typeof sort)}
            className="rounded-full border border-border bg-cream px-3.5 py-2 text-xs font-medium text-espresso"
          >
            <option value="highest">Highest Match</option>
            <option value="lowest">Lowest Match</option>
            <option value="skills">Skill Score</option>
            <option value="experience">Experience Score</option>
          </select>
        </div>
      </div>

      {/* Candidate Table */}
      <div className="editorial-card overflow-hidden rounded-3xl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-teal text-xs uppercase tracking-wider text-cream">
              <tr>
                <th className="px-4 py-3.5">Pick</th>
                <th className="px-4 py-3.5">Rank</th>
                <th className="px-4 py-3.5">Candidate</th>
                <th className="px-4 py-3.5">Match</th>
                <th className="px-4 py-3.5">Quality</th>
                <th className="px-4 py-3.5">Evidence</th>
                <th className="px-4 py-3.5">Skills</th>
                <th className="px-4 py-3.5">Status</th>
                <th className="px-4 py-3.5 text-right">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/70">
              {results?.items.map((row) => (
                <tr key={row.candidate_id} className="hover:bg-ivory/45">
                  <td className="px-4 py-3">
                    <input
                      type="checkbox"
                      aria-label={`Select ${row.candidate_name}`}
                      checked={selectedIds.includes(row.candidate_id)}
                      onChange={() => toggleSelect(row.candidate_id)}
                      className="h-4 w-4 accent-teal"
                    />
                  </td>
                  <td className="px-4 py-3 font-semibold text-muted">#{row.rank}</td>
                  <td className="px-4 py-3">
                    <p className="font-semibold text-espresso">{row.candidate_name}</p>
                    <p className="text-xs text-muted">{row.candidate_email ?? 'No email extracted'}</p>
                  </td>
                  <td className="px-4 py-3 font-bold text-terracotta">
                    {row.match_score.toFixed(1)}%
                  </td>
                  <td className="px-4 py-3 text-teal">{row.resume_quality_score.toFixed(1)}%</td>
                  <td className="px-4 py-3">{row.evidence_coverage_score.toFixed(1)}%</td>
                  <td className="px-4 py-3 text-xs">
                    {row.skills_score !== null ? `${row.skills_score.toFixed(0)}%` : 'N/A'}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${
                        row.processing_status === 'completed'
                          ? 'bg-teal/10 text-teal'
                          : row.processing_status === 'failed'
                            ? 'bg-danger/10 text-danger'
                            : 'bg-warning/10 text-warning'
                      }`}
                    >
                      {row.processing_status.replace('_', ' ')}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    {row.analysis_id ? (
                      <Link
                        to={`/hr/batches/${activeBatchId}/candidates/${row.candidate_id}`}
                        className="inline-flex items-center gap-1 font-semibold text-teal hover:underline"
                      >
                        View
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    ) : (
                      <span className="text-xs text-muted">Unavailable</span>
                    )}
                  </td>
                </tr>
              ))}
              {results && results.items.length === 0 && (
                <tr>
                  <td colSpan={9} className="px-6 py-10 text-center text-sm text-muted">
                    No candidates match the current filter criteria.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pagination */}
      {results && results.total > results.page_size && (
        <div className="flex items-center justify-end gap-2 text-xs">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="rounded-full border border-border bg-cream px-4 py-1.5 disabled:opacity-50"
          >
            Previous
          </button>
          <span className="text-muted">Page {page}</span>
          <button
            type="button"
            disabled={page * results.page_size >= results.total}
            onClick={() => setPage((p) => p + 1)}
            className="rounded-full border border-border bg-cream px-4 py-1.5 disabled:opacity-50"
          >
            Next
          </button>
        </div>
      )}
    </div>
  )
}
