import { ExternalLink, ShieldCheck } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { phaseCService } from '@/services/student/phaseCService'
import type { UnifiedEvidenceItem } from '@/types/phaseC'

export default function EvidenceDashboard() {
  const [items, setItems] = useState<UnifiedEvidenceItem[]>([])
  const [counts, setCounts] = useState<Record<string, number>>({})
  const [sourceFilter, setSourceFilter] = useState<'all' | 'github' | 'project' | 'certificate' | 'resume'>('all')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    phaseCService
      .getEvidenceDashboard()
      .then((res) => {
        setItems(res.items)
        setCounts(res.counts)
      })
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <FullPageLoader message="Loading your unified evidence vault…" />

  const filtered = sourceFilter === 'all' ? items : items.filter((i) => i.source === sourceFilter)

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-accent text-2xl text-terracotta">Provenance Vault</p>
          <h1 className="font-display text-3xl font-semibold text-espresso">Unified Evidence Dashboard</h1>
          <p className="mt-1 text-sm text-muted">
            Every skill signal traced back to its exact source — resume, GitHub, live project, or
            certificate.
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/student/github" className="rounded-full bg-teal px-4 py-2 text-xs font-semibold text-cream">
            + GitHub
          </Link>
          <Link to="/student/certificates" className="rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso">
            + Certificate
          </Link>
        </div>
      </div>

      <section className="grid gap-4 sm:grid-cols-4">
        {(['resume', 'github', 'project', 'certificate'] as const).map((src) => (
          <div key={src} className="editorial-card rounded-2xl p-4">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-muted">{src}</p>
            <p className="mt-1 font-display text-3xl font-semibold text-espresso">{counts[src] ?? 0}</p>
          </div>
        ))}
      </section>

      <div className="flex flex-wrap gap-2">
        {(['all', 'github', 'project', 'certificate', 'resume'] as const).map((f) => (
          <button
            key={f}
            type="button"
            onClick={() => setSourceFilter(f)}
            className={`cursor-pointer rounded-full px-4 py-1.5 text-xs font-semibold capitalize transition ${
              sourceFilter === f ? 'bg-teal text-cream' : 'border border-border bg-cream text-muted hover:text-espresso'
            }`}
          >
            {f}
          </button>
        ))}
      </div>

      <div className="space-y-3">
        {filtered.map((item) => (
          <article key={`${item.source}-${item.id}`} className="editorial-card rounded-3xl p-5">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <span className="rounded-full bg-ivory px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-terracotta">
                  {item.source}
                </span>
                <h2 className="mt-1.5 font-heading text-lg text-espresso">{item.title}</h2>
                <p className="mt-1 text-xs text-muted">{item.summary}</p>
              </div>
              <span className="rounded-full bg-teal/10 px-3 py-1 text-[11px] font-semibold capitalize text-teal">
                {item.status.replace(/_/g, ' ')}
              </span>
            </div>
            {item.url && (
              <a href={item.url} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-teal hover:underline">
                Source Link <ExternalLink className="h-3 w-3" />
              </a>
            )}
          </article>
        ))}
        {filtered.length === 0 && (
          <div className="editorial-card rounded-3xl p-10 text-center">
            <ShieldCheck className="mx-auto h-7 w-7 text-teal/70" />
            <p className="mt-2 text-sm text-muted">No evidence items match this filter yet.</p>
          </div>
        )}
      </div>
    </div>
  )
}
