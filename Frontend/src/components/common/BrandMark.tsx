import { cn } from '@/lib/utils'

interface BrandMarkProps {
  tone?: 'terracotta' | 'teal' | 'cream'
  className?: string
  showSubtitle?: boolean
}

export default function BrandMark({
  tone = 'terracotta',
  className,
  showSubtitle = false,
}: BrandMarkProps) {
  const badgeColor =
    tone === 'teal'
      ? 'bg-teal text-cream'
      : tone === 'cream'
        ? 'bg-cream text-espresso'
        : 'bg-terracotta text-cream'
  const textColor = tone === 'cream' ? 'text-cream' : 'text-espresso'

  return (
    <div className={cn('inline-flex items-center gap-3', className)}>
      <span
        className={cn(
          'flex h-10 w-10 items-center justify-center rounded-2xl shadow-sm',
          badgeColor,
        )}
        aria-hidden="true"
      >
        <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2.2">
          <path d="M5 6.5L11.5 18L19 6.5" strokeLinecap="round" strokeLinejoin="round" />
          <circle cx="18.5" cy="17.5" r="2" fill="currentColor" stroke="none" />
        </svg>
      </span>
      <span className="flex flex-col leading-none">
        <span className={cn('font-display text-xl font-semibold tracking-tight', textColor)}>
          VerityHire
        </span>
        {showSubtitle && (
          <span
            className={cn(
              'mt-0.5 text-[10px] font-medium uppercase tracking-[0.2em]',
              tone === 'cream' ? 'text-cream/75' : 'text-muted',
            )}
          >
            Career &amp; Talent Intelligence
          </span>
        )}
      </span>
    </div>
  )
}
