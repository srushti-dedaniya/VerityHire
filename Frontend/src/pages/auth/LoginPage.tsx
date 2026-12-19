import { zodResolver } from '@hookform/resolvers/zod'
import { AlertCircle, ArrowRight, CheckCircle2 } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import { getDashboardPathForRole, useAuth } from '@/context/AuthContext'
import { loginSchema, type LoginFormValues } from '@/features/authentication/validationSchemas'
import { extractApiErrorMessage } from '@/services/api/client'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [serverError, setServerError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '', remember_me: false },
  })

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null)
    setSuccessMessage(null)
    try {
      const authenticatedUser = await login(values)
      setSuccessMessage(`Welcome back, ${authenticatedUser.full_name}.`)
      const target = getDashboardPathForRole(authenticatedUser.role)
      const requestedFrom = (location.state as { from?: string } | null)?.from
      const isAllowedRedirect =
        requestedFrom &&
        ((authenticatedUser.role === 'STUDENT' && requestedFrom.startsWith('/student')) ||
          (authenticatedUser.role === 'HR' && requestedFrom.startsWith('/hr')))
      navigate(isAllowedRedirect ? requestedFrom : target, { replace: true })
    } catch (err) {
      setServerError(extractApiErrorMessage(err, 'Unable to sign in. Please try again.'))
    }
  }

  return (
    <div className="editorial-panel animate-fade-in grid w-full max-w-5xl overflow-hidden rounded-[2rem] lg:grid-cols-12">
      {/* Left editorial panel */}
      <div className="relative flex flex-col justify-between bg-teal p-9 text-cream lg:col-span-5 lg:p-11">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-16 -right-12 h-56 w-56 rounded-[62%_38%_46%_54%/55%_42%_58%_45%] bg-terracotta/25"
        />
        <div className="relative">
          <p className="font-accent text-2xl text-beige">Editorial career intelligence</p>
          <h1 className="mt-3 font-display text-4xl font-semibold leading-tight text-cream">
            Where proven craft meets thoughtful hiring.
          </h1>
          <p className="mt-4 text-sm leading-relaxed text-cream/80">
            Sign in to continue shaping your career readiness portfolio or orchestrating
            evidence-backed recruitment pipelines.
          </p>
        </div>

        <div className="relative mt-10 space-y-4 border-t border-cream/15 pt-6">
          <div className="flex items-start gap-3">
            <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-terracotta" />
            <p className="text-xs leading-relaxed text-cream/85">
              One unified account architecture — tailored experiences for Students and HR teams.
            </p>
          </div>
          <div className="flex items-start gap-3">
            <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-beige" />
            <p className="text-xs leading-relaxed text-cream/85">
              Protected by Argon2id hashing, short-lived JWTs, and rotating HttpOnly sessions.
            </p>
          </div>
        </div>
      </div>

      {/* Right form panel */}
      <div className="bg-cream p-8 sm:p-11 lg:col-span-7">
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-terracotta">
          Welcome Back
        </p>
        <h2 className="mt-2 font-heading text-3xl text-espresso">Sign in to VerityHire</h2>
        <p className="mt-1.5 text-sm text-muted">
          Use your registered Student or HR credentials to enter your workspace.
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

        {successMessage && (
          <div
            role="status"
            className="mt-5 flex items-start gap-2.5 rounded-2xl border border-teal/30 bg-teal/5 px-4 py-3 text-sm text-teal"
          >
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{successMessage}</span>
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

          <EditorialInput
            label="Password"
            allowPasswordToggle
            autoComplete="current-password"
            placeholder="Enter your password"
            error={errors.password?.message}
            {...register('password')}
          />

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-muted">
              <input
                type="checkbox"
                className="h-4 w-4 rounded border-border accent-terracotta"
                {...register('remember_me')}
              />
              <span>Remember me on this device</span>
            </label>
            <Link
              to="/forgot-password"
              className="text-sm font-medium text-teal underline-offset-4 hover:underline"
            >
              Forgot password?
            </Link>
          </div>

          <EditorialButton
            type="submit"
            variant="terracotta"
            fullWidth
            isLoading={isSubmitting}
            loadingText="Signing in…"
          >
            Sign In
            <ArrowRight className="ml-1 inline h-4 w-4" />
          </EditorialButton>
        </form>

        <div className="mt-7 border-t border-border/80 pt-6 text-center text-sm text-muted">
          New to VerityHire?{' '}
          <Link to="/register" className="font-semibold text-terracotta hover:underline">
            Create an account
          </Link>
        </div>
      </div>
    </div>
  )
}
