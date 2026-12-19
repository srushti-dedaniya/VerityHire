import { Briefcase } from 'lucide-react'
import { useEffect, useState } from 'react'
import FullPageLoader from '@/components/common/FullPageLoader'
import { phaseEService } from '@/services/phaseEService'

interface AppItem {
  id: string
  reference_id: string
  job_title: string
  company_name: string
  status: string
  applied_at: string
  match_snapshot: { match_score?: number }
  history: Array<{ id: string; previous_status: string | null; new_status: string; reason: string | null; created_at: string }>
}

export default function ApplicationTracker() {
  const [items, setItems] = useState<AppItem[]>([])
  const [loading, setLoading] = useState(true)

  const refresh = () => phaseEService.listStudentApplications().then(setItems).finally(() => setLoading(false))
  useEffect(() => {
    refresh()
  }, [])

  const handleWithdraw = async (id: string) => {
    await phaseEService.withdrawApplication(id)
    refresh()
  }

  if (loading) return <FullPageLoader message="Loading your applications…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <p className="font-accent text-2xl text-terracotta">Progress</p>
        <h1 className="font-display text-3xl font-semibold text-espresso">My Applications</h1>
      </div>

      {items.length === 0 ? (
        <div className="editorial-card rounded-3xl p-10 text-center">
          <Briefcase className="mx-auto h-7 w-7 text-terracotta/70" />
          <p className="mt-2 text-sm text-muted">You have not applied to any jobs yet.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {items.map((a) => (
            <article key={a.id} className="editorial-card rounded-3xl p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-muted">
                    {a.reference_id}
                  </p>
                  <h2 className="font-heading text-xl text-espresso">{a.job_title}</h2>
                  <p className="text-xs text-teal">{a.company_name}</p>
                </div>
                <div className="flex items-center gap-2.5">
                  <span className="rounded-full bg-teal/10 px-3 py-1 text-xs font-semibold capitalize text-teal">
                    {a.status.replace(/_/g, ' ')}
                  </span>
                  {!['selected', 'rejected', 'withdrawn'].includes(a.status) && (
                    <button
                      type="button"
                      onClick={() => handleWithdraw(a.id)}
                      className="cursor-pointer rounded-full border border-border bg-cream px-3 py-1 text-xs font-semibold text-danger"
                    >
                      Withdraw
                    </button>
                  )}
                </div>
              </div>
              {a.history.length > 0 && (
                <div className="mt-4 border-t border-border/70 pt-3">
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-muted">
                    Status Timeline
                  </p>
                  <ul className="mt-2 space-y-1 text-xs text-espresso">
                    {a.history.map((h) => (
                      <li key={h.id}>
                        <strong className="capitalize">{h.new_status.replace(/_/g, ' ')}</strong> ·{' '}
                        <span className="text-muted">{new Date(h.created_at).toLocaleString()}</span>
                        {h.reason ? ` — ${h.reason}` : ''}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
