import { zodResolver } from '@hookform/resolvers/zod'
import { AlertCircle, CheckCircle2 } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useSearchParams } from 'react-router-dom'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import {
  resetPasswordSchema,
  type ResetPasswordFormValues,
} from '@/features/authentication/validationSchemas'
import { extractApiErrorMessage } from '@/services/api/client'
import { authService } from '@/services/auth/authService'

export default function ResetPasswordPage() {
  const [searchParams] = useSearchParams()
  const initialToken = searchParams.get('token') ?? ''
  const [serverMessage, setServerMessage] = useState<string | null>(null)
  const [serverError, setServerError] = useState<string | null>(null)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ResetPasswordFormValues>({
    resolver: zodResolver(resetPasswordSchema),
    defaultValues: { token: initialToken, new_password: '', confirm_password: '' },
  })

  const onSubmit = async (values: ResetPasswordFormValues) => {
    setServerError(null)
    setServerMessage(null)
    try {
      const resp = await authService.resetPassword(values)
      setServerMessage(resp.message)
    } catch (err) {
      setServerError(extractApiErrorMessage(err, 'Invalid or expired reset token.'))
    }
  }

  return (
    <div className="editorial-panel animate-fade-in w-full max-w-lg rounded-[2rem] p-8 sm:p-11">
      <p className="font-accent text-xl text-teal">Fresh credentials</p>
      <h1 className="mt-1 font-display text-3xl font-semibold text-espresso">Reset your password</h1>
      <p className="mt-2 text-sm text-muted">
        Choose a strong new password. All existing sessions will be signed out for safety.
      </p>

      {serverError && (
        <div
          role="alert"
          className="mt-5 flex items-start gap-2.5 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{serverError}</span>
        </div>
      )}

      {serverMessage && (
        <div
          role="status"
          className="mt-5 flex items-start gap-2.5 rounded-2xl border border-teal/30 bg-teal/5 px-4 py-3 text-sm text-teal"
        >
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <div>
            <p>{serverMessage}</p>
            <Link to="/login" className="mt-1 inline-block font-semibold underline">
              Proceed to Sign In
            </Link>
          </div>
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} noValidate className="mt-6 space-y-5">
        <EditorialInput
          label="Reset Token"
          placeholder="Paste token from reset link"
          error={errors.token?.message}
          {...register('token')}
        />
        <EditorialInput
          label="New Password"
          allowPasswordToggle
          autoComplete="new-password"
          placeholder="Min 8 chars, mixed & symbol"
          error={errors.new_password?.message}
          {...register('new_password')}
        />
        <EditorialInput
          label="Confirm New Password"
          allowPasswordToggle
          autoComplete="new-password"
          placeholder="Re-enter new password"
          error={errors.confirm_password?.message}
          {...register('confirm_password')}
        />
        <EditorialButton
          type="submit"
          variant="terracotta"
          fullWidth
          isLoading={isSubmitting}
          loadingText="Updating password…"
        >
          Update Password
        </EditorialButton>
      </form>
    </div>
  )
}
