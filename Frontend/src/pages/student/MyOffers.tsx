import { Award } from 'lucide-react'
import { useEffect, useState } from 'react'
import FullPageLoader from '@/components/common/FullPageLoader'
import { phaseEService } from '@/services/phaseEService'

interface OfferItem {
  id: string
  job_title: string
  company_name: string
  compensation_text: string | null
  joining_date: string | null
  offer_notes: string | null
  status: string
}

export default function MyOffers() {
  const [offers, setOffers] = useState<OfferItem[]>([])
  const [loading, setLoading] = useState(true)

  const refresh = () => phaseEService.listStudentOffers().then(setOffers).finally(() => setLoading(false))
  useEffect(() => {
    refresh()
  }, [])

  if (loading) return <FullPageLoader message="Loading your offers…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <p className="font-accent text-2xl text-terracotta">Decisions</p>
        <h1 className="font-display text-3xl font-semibold text-espresso">My Job Offers</h1>
      </div>

      {offers.length === 0 ? (
        <div className="editorial-card rounded-3xl p-10 text-center">
          <Award className="mx-auto h-7 w-7 text-teal/70" />
          <p className="mt-2 text-sm text-muted">No job offers received yet.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {offers.map((o) => (
            <article key={o.id} className="editorial-card rounded-3xl p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="font-heading text-2xl text-espresso">{o.job_title}</h2>
                  <p className="text-sm text-teal">{o.company_name}</p>
                  {o.compensation_text && (
                    <p className="mt-2 text-sm text-espresso">Compensation: <strong>{o.compensation_text}</strong></p>
                  )}
                  {o.offer_notes && <p className="mt-1 text-xs text-muted">{o.offer_notes}</p>}
                </div>
                <span className="rounded-full bg-ivory px-3 py-1 text-xs font-semibold capitalize text-espresso">
                  {o.status}
                </span>
              </div>
              {o.status === 'sent' && (
                <div className="mt-4 flex gap-2.5">
                  <button
                    type="button"
                    onClick={async () => {
                      await phaseEService.acceptOffer(o.id)
                      refresh()
                    }}
                    className="cursor-pointer rounded-full bg-teal px-5 py-2 text-xs font-semibold text-cream"
                  >
                    Accept Offer
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      await phaseEService.declineOffer(o.id, 'Declined by candidate')
                      refresh()
                    }}
                    className="cursor-pointer rounded-full border border-border bg-cream px-5 py-2 text-xs font-semibold text-danger"
                  >
                    Decline
                  </button>
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
