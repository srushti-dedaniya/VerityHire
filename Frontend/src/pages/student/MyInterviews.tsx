import { CalendarClock, Video } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { phaseDService } from '@/services/assessment/phaseDService'

interface InterviewItem {
  id: string
  interview_type: string
  recruiter_name: string
  scheduled_at: string
  duration_minutes: number
  status: string
}

export default function MyInterviews() {
  const [items, setItems] = useState<InterviewItem[]>([])
  const [loading, setLoading] = useState(true)

  const refresh = () => phaseDService.listInterviews().then(setItems).finally(() => setLoading(false))
  useEffect(() => {
    refresh()
  }, [])

  if (loading) return <FullPageLoader message="Loading your interviews…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <p className="font-accent text-2xl text-terracotta">Schedule</p>
        <h1 className="font-display text-3xl font-semibold text-espresso">My Interviews</h1>
      </div>

      {items.length === 0 ? (
        <div className="editorial-card rounded-3xl p-10 text-center">
          <CalendarClock className="mx-auto h-8 w-8 text-teal/70" />
          <p className="mt-2 text-sm text-muted">No interviews scheduled yet.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((iv) => (
            <div key={iv.id} className="editorial-card flex flex-wrap items-center justify-between gap-4 rounded-3xl p-6">
              <div>
                <h2 className="font-heading text-xl text-espresso">{iv.interview_type}</h2>
                <p className="text-xs text-muted">
                  With {iv.recruiter_name} · {new Date(iv.scheduled_at).toLocaleString()} ({iv.duration_minutes} min)
                </p>
              </div>
              <div className="flex items-center gap-2.5">
                {iv.status === 'scheduled' && (
                  <button
                    type="button"
                    onClick={async () => {
                      await phaseDService.acceptInterview(iv.id)
                      refresh()
                    }}
                    className="cursor-pointer rounded-full border border-teal px-4 py-1.5 text-xs font-semibold text-teal"
                  >
                    Accept
                  </button>
                )}
                {iv.status !== 'cancelled' && (
                  <Link
                    to={`/student/interviews/${iv.id}/room`}
                    className="inline-flex items-center gap-1.5 rounded-full bg-teal px-4 py-1.5 text-xs font-semibold text-cream"
                  >
                    <Video className="h-3.5 w-3.5" />
                    Join Room
                  </Link>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
