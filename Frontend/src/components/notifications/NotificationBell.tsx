import { Bell } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { phaseEService } from '@/services/phaseEService'

export default function NotificationBell({ to }: { to: string }) {
  const [count, setCount] = useState(0)

  useEffect(() => {
    let active = true
    phaseEService
      .getUnreadCount()
      .then((res) => {
        if (active) setCount(res.unread_count)
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])

  return (
    <Link
      to={to}
      aria-label={`Notifications (${count} unread)`}
      className="relative inline-flex h-9 w-9 items-center justify-center rounded-full border border-border bg-cream text-espresso transition hover:bg-beige/60"
    >
      <Bell className="h-4 w-4" />
      {count > 0 && (
        <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-terracotta px-1 text-[10px] font-bold text-cream">
          {count > 99 ? '99+' : count}
        </span>
      )}
    </Link>
  )
}
