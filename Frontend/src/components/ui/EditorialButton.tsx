import { Loader2 } from 'lucide-react'
import type { ButtonHTMLAttributes } from 'react'
import { cn } from '@/lib/utils'

interface EditorialButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'terracotta' | 'teal' | 'outline' | 'ghost'
  isLoading?: boolean
  loadingText?: string
  fullWidth?: boolean
}

export default function EditorialButton({
  variant = 'terracotta',
  isLoading = false,
  loadingText,
  fullWidth = false,
  disabled,
  className,
  children,
  ...props
}: EditorialButtonProps) {
  const styles = {
    terracotta:
      'bg-terracotta text-cream hover:bg-terracotta-dark focus-visible:ring-terracotta/40 shadow-sm',
    teal: 'bg-teal text-cream hover:bg-teal-dark focus-visible:ring-teal/40 shadow-sm',
    outline:
      'border border-border bg-cream text-espresso hover:bg-beige/60 focus-visible:ring-espresso/20',
    ghost: 'text-espresso hover:bg-beige/60 focus-visible:ring-espresso/20',
  }[variant]

  return (
    <button
      disabled={disabled || isLoading}
      className={cn(
        'inline-flex cursor-pointer items-center justify-center gap-2 rounded-full px-6 py-3 text-sm font-semibold tracking-wide transition duration-200 focus-visible:outline-none focus-visible:ring-2 disabled:cursor-not-allowed disabled:opacity-60',
        fullWidth && 'w-full',
        styles,
        className,
      )}
      {...props}
    >
      {isLoading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
      <span>{isLoading && loadingText ? loadingText : children}</span>
    </button>
  )
}
