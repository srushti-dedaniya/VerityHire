import { Eye, EyeOff } from 'lucide-react'
import { forwardRef, useId, useState, type InputHTMLAttributes } from 'react'
import { cn } from '@/lib/utils'

interface EditorialInputProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  error?: string
  helperText?: string
  allowPasswordToggle?: boolean
}

const EditorialInput = forwardRef<HTMLInputElement, EditorialInputProps>(function EditorialInput(
  { label, error, helperText, allowPasswordToggle = false, type = 'text', className, id, ...props },
  ref,
) {
  const generatedId = useId()
  const inputId = id ?? generatedId
  const [showPassword, setShowPassword] = useState(false)
  const resolvedType = allowPasswordToggle ? (showPassword ? 'text' : 'password') : type

  return (
    <div className="space-y-1.5">
      <label htmlFor={inputId} className="block text-xs font-semibold uppercase tracking-[0.12em] text-espresso/85">
        {label}
      </label>
      <div className="relative">
        <input
          ref={ref}
          id={inputId}
          type={resolvedType}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? `${inputId}-error` : helperText ? `${inputId}-hint` : undefined}
          className={cn(
            'w-full rounded-2xl border bg-cream px-4 py-3 text-sm text-espresso placeholder:text-muted/65 transition focus:outline-none focus:ring-2',
            allowPasswordToggle && 'pr-11',
            error
              ? 'border-danger focus:border-danger focus:ring-danger/20'
              : 'border-border focus:border-terracotta focus:ring-terracotta/20',
            className,
          )}
          {...props}
        />
        {allowPasswordToggle && (
          <button
            type="button"
            onClick={() => setShowPassword((prev) => !prev)}
            aria-label={showPassword ? 'Hide password' : 'Show password'}
            className="absolute right-3 top-1/2 -translate-y-1/2 cursor-pointer rounded-full p-1 text-muted transition hover:text-espresso"
          >
            {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        )}
      </div>
      {error ? (
        <p id={`${inputId}-error`} role="alert" className="text-xs font-medium text-danger">
          {error}
        </p>
      ) : helperText ? (
        <p id={`${inputId}-hint`} className="text-xs text-muted">
          {helperText}
        </p>
      ) : null}
    </div>
  )
})

export default EditorialInput
