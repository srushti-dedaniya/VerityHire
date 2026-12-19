import { Bell, CheckCheck, Trash2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { phaseEService } from '@/services/phaseEService'

interface NotifItem {
  id: string
  title: string
  message: string
  action_url: string | null
  is_read: boolean
  created_at: string
}

export default function NotificationsPage() {
  const [items, setItems] = useState<NotifItem[]>([])
  const [loading, setLoading] = useState(true)

  const refresh = () => phaseEService.listNotifications(false).then((res) => setItems(res.items ?? [])).finally(() => setLoading(false))
  useEffect(() => {
    refresh()
  }, [])

  if (loading) return <FullPageLoader message="Loading notifications…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="font-accent text-2xl text-terracotta">Updates</p>
          <h1 className="font-display text-3xl font-semibold text-espresso">Notifications</h1>
        </div>
        {items.some((i) => !i.is_read) && (
          <button
            type="button"
            onClick={async () => {
              await phaseEService.markAllRead()
              refresh()
            }}
            className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso"
          >
            <CheckCheck className="h-4 w-4 text-teal" />
            Mark All Read
          </button>
        )}
      </div>

      {items.length === 0 ? (
        <div className="editorial-card rounded-3xl p-10 text-center">
          <Bell className="mx-auto h-7 w-7 text-muted" />
          <p className="mt-2 text-sm text-muted">You are all caught up.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <article
              key={n.id}
              className={`editorial-card flex items-start justify-between gap-4 rounded-2xl p-5 ${
                n.is_read ? 'opacity-75' : 'border-l-4 border-l-terracotta'
              }`}
            >
              <div>
                <h2 className="text-sm font-semibold text-espresso">{n.title}</h2>
                <p className="mt-1 text-xs text-muted">{n.message}</p>
                <div className="mt-2 flex items-center gap-3 text-[11px] text-muted">
                  <span>{new Date(n.created_at).toLocaleString()}</span>
                  {n.action_url && (
                    <Link to={n.action_url} className="font-semibold text-teal hover:underline">
                      Open →
                    </Link>
                  )}
                </div>
              </div>
              <div className="flex items-center gap-2">
                {!n.is_read && (
                  <button
                    type="button"
                    onClick={async () => {
                      await phaseEService.markRead(n.id)
                      refresh()
                    }}
                    className="cursor-pointer text-xs font-semibold text-teal hover:underline"
                  >
                    Mark read
                  </button>
                )}
                <button
                  type="button"
                  aria-label="Delete notification"
                  onClick={async () => {
                    await phaseEService.deleteNotification(n.id)
                    refresh()
                  }}
                  className="cursor-pointer text-muted hover:text-danger"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
