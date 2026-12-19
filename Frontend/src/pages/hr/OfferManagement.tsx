import { AlertCircle, Gift } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseEService } from '@/services/phaseEService'

interface HROffer {
  id: string
  application_id: string
  job_title: string
  company_name: string
  candidate_name: string
  compensation_text: string | null
  joining_date: string | null
  expires_at: string | null
  status: string
  decline_reason: string | null
  responded_at: string | null
  created_at: string
}

const OFFER_BADGE: Record<string, string> = {
  draft: 'bg-beige text-espresso',
  sent: 'bg-teal/15 text-teal',
  accepted: 'bg-emerald-100 text-emerald-800',
  declined: 'bg-terracotta/15 text-terracotta',
  withdrawn: 'bg-border/70 text-muted',
  expired: 'bg-amber-100 text-amber-800',
}

export default function OfferManagement() {
  const [offers, setOffers] = useState<HROffer[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = () => {
    setLoading(true)
    phaseEService
      .listHROffers()
      .then((res) => setOffers(res ?? []))
      .catch((err) => setError(extractApiErrorMessage(err, 'Could not load offers.')))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    load()
  }, [])

  const handleWithdraw = async (offerId: string) => {
    setError(null)
    try {
      await phaseEService.withdrawOffer(offerId)
      load()
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not withdraw offer.'))
    }
  }

  if (loading) return <FullPageLoader message="Loading issued offers…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-teal">Offers</p>
        <h1 className="font-display text-3xl font-semibold text-espresso">Offer Management</h1>
        <p className="mt-1 text-sm text-muted">
          Track candidate responses, compensation terms, and withdraw pending offers if needed.
        </p>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {offers.length === 0 ? (
        <div className="editorial-card rounded-3xl p-10 text-center">
          <Gift className="mx-auto h-7 w-7 text-terracotta/70" />
          <p className="mt-2 text-sm text-muted">
            No offers issued yet. Select a candidate from a job pipeline to send an offer.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {offers.map((offer) => (
            <article key={offer.id} className="editorial-card rounded-3xl p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="font-heading text-xl text-espresso">{offer.candidate_name}</h2>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${
                        OFFER_BADGE[offer.status] ?? 'bg-beige text-espresso'
                      }`}
                    >
                      {offer.status}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-teal">
                    {offer.job_title} · {offer.company_name}
                  </p>
                  <p className="mt-1 text-xs text-muted">
                    {offer.compensation_text ? `Compensation: ${offer.compensation_text} · ` : ''}
                    {offer.joining_date
                      ? `Joining: ${new Date(offer.joining_date).toLocaleDateString()} · `
                      : ''}
                    {offer.expires_at
                      ? `Expires: ${new Date(offer.expires_at).toLocaleDateString()}`
                      : ''}
                  </p>
                  {offer.decline_reason && (
                    <p className="mt-2 rounded-xl bg-terracotta/5 px-3 py-1.5 text-xs text-terracotta">
                      Decline reason: {offer.decline_reason}
                    </p>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  <Link
                    to={`/hr/applications/${offer.application_id}`}
                    className="rounded-full border border-border bg-cream px-3.5 py-1.5 text-xs font-semibold text-espresso hover:bg-beige/60"
                  >
                    View Application
                  </Link>
                  {(offer.status === 'draft' || offer.status === 'sent') && (
                    <button
                      type="button"
                      onClick={() => handleWithdraw(offer.id)}
                      className="cursor-pointer rounded-full border border-danger/30 bg-danger/5 px-3.5 py-1.5 text-xs font-semibold text-danger hover:bg-danger/10"
                    >
                      Withdraw
                    </button>
                  )}
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
