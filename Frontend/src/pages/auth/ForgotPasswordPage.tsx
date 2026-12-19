import { zodResolver } from '@hookform/resolvers/zod'
import { AlertCircle, ArrowLeft, CheckCircle2 } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link } from 'react-router-dom'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import {
  forgotPasswordSchema,
  type ForgotPasswordFormValues,
} from '@/features/authentication/validationSchemas'
import { extractApiErrorMessage } from '@/services/api/client'
import { authService } from '@/services/auth/authService'

export default function ForgotPasswordPage() {
  const [serverMessage, setServerMessage] = useState<string | null>(null)
  const [serverError, setServerError] = useState<string | null>(null)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ForgotPasswordFormValues>({
    resolver: zodResolver(forgotPasswordSchema),
    defaultValues: { email: '' },
  })

  const onSubmit = async (values: ForgotPasswordFormValues) => {
    setServerError(null)
    setServerMessage(null)
    try {
      const resp = await authService.forgotPassword(values.email)
      setServerMessage(resp.message)
    } catch (err) {
      setServerError(extractApiErrorMessage(err, 'Unable to request password reset right now.'))
    }
  }

  return (
    <div className="editorial-panel animate-fade-in w-full max-w-lg rounded-[2rem] p-8 sm:p-11">
      <Link
        to="/login"
        className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.14em] text-muted transition hover:text-espresso"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        Back to Sign In
      </Link>

      <p className="mt-5 font-accent text-xl text-terracotta">Account recovery</p>
      <h1 className="mt-1 font-display text-3xl font-semibold text-espresso">
        Forgot your password?
      </h1>
      <p className="mt-2 text-sm text-muted">
        Enter the email address associated with your VerityHire account. We will prepare a
        single-use reset link.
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
          <span>
            {serverMessage} In local development, inspect{' '}
            <code className="rounded bg-beige/70 px-1 py-0.5 text-xs">
              Backend/storage/temporary/dev_password_resets.log
            </code>
            .
          </span>
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} noValidate className="mt-6 space-y-5">
        <EditorialInput
          label="Email Address"
          type="email"
          autoComplete="email"
          placeholder="you@domain.com"
          error={errors.email?.message}
          {...register('email')}
        />
        <EditorialButton
          type="submit"
          variant="teal"
          fullWidth
          isLoading={isSubmitting}
          loadingText="Preparing link…"
        >
          Send Reset Link
        </EditorialButton>
      </form>
    </div>
  )
}
