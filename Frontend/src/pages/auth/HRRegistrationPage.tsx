import { zodResolver } from '@hookform/resolvers/zod'
import { AlertCircle, ArrowLeft, BriefcaseBusiness } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import { useAuth } from '@/context/AuthContext'
import {
  hrRegisterSchema,
  type HRRegisterFormValues,
} from '@/features/authentication/validationSchemas'
import { extractApiErrorMessage } from '@/services/api/client'

export default function HRRegistrationPage() {
  const { registerHR } = useAuth()
  const navigate = useNavigate()
  const [serverError, setServerError] = useState<string | null>(null)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<HRRegisterFormValues>({
    resolver: zodResolver(hrRegisterSchema),
    defaultValues: {
      full_name: '',
      email: '',
      password: '',
      confirm_password: '',
      company_name: '',
      company_website: '',
      designation: '',
      industry: '',
    },
  })

  const onSubmit = async (values: HRRegisterFormValues) => {
    setServerError(null)
    try {
      await registerHR({
        ...values,
        company_website: values.company_website || undefined,
      })
      navigate('/hr/dashboard', { replace: true })
    } catch (err) {
      setServerError(extractApiErrorMessage(err, 'Unable to create HR account.'))
    }
  }

  return (
    <div className="editorial-panel animate-fade-in w-full max-w-2xl rounded-[2rem] p-8 sm:p-11">
      <Link
        to="/register"
        className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.14em] text-muted transition hover:text-espresso"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        Change Role
      </Link>

      <div className="mt-4 flex items-center gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-teal text-cream">
          <BriefcaseBusiness className="h-5 w-5" />
        </div>
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-teal">
            HR &amp; Recruiter Account
          </p>
          <h1 className="font-display text-3xl font-semibold text-espresso">
            Set up your talent workspace
          </h1>
        </div>
      </div>

      {serverError && (
        <div
          role="alert"
          className="mt-5 flex items-start gap-2.5 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{serverError}</span>
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} noValidate className="mt-6 space-y-5">
        <div className="grid gap-4 sm:grid-cols-2">
          <EditorialInput
            label="Full Name"
            autoComplete="name"
            placeholder="Rohan Mehta"
            error={errors.full_name?.message}
            {...register('full_name')}
          />
          <EditorialInput
            label="Work Email"
            type="email"
            autoComplete="email"
            placeholder="rohan@company.com"
            error={errors.email?.message}
            {...register('email')}
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <EditorialInput
            label="Password"
            allowPasswordToggle
            autoComplete="new-password"
            placeholder="Min 8 chars, mixed & symbol"
            error={errors.password?.message}
            {...register('password')}
          />
          <EditorialInput
            label="Confirm Password"
            allowPasswordToggle
            autoComplete="new-password"
            placeholder="Re-enter password"
            error={errors.confirm_password?.message}
            {...register('confirm_password')}
          />
        </div>

        <div className="border-t border-border/80 pt-5">
          <p className="mb-4 font-heading text-xl text-espresso">Organization Details</p>
          <div className="grid gap-4 sm:grid-cols-2">
            <EditorialInput
              label="Company Name"
              placeholder="e.g. Northstar Systems"
              error={errors.company_name?.message}
              {...register('company_name')}
            />
            <EditorialInput
              label="Company Website"
              type="url"
              placeholder="https://company.com"
              error={errors.company_website?.message}
              {...register('company_website')}
            />
            <EditorialInput
              label="Designation"
              placeholder="e.g. Talent Acquisition Lead"
              error={errors.designation?.message}
              {...register('designation')}
            />
            <EditorialInput
              label="Industry"
              placeholder="e.g. Software & Cloud"
              error={errors.industry?.message}
              {...register('industry')}
            />
          </div>
        </div>

        <EditorialButton
          type="submit"
          variant="teal"
          fullWidth
          isLoading={isSubmitting}
          loadingText="Creating HR account…"
        >
          Create HR Account
        </EditorialButton>
      </form>

      <p className="mt-6 text-center text-sm text-muted">
        Already registered?{' '}
        <Link to="/login" className="font-semibold text-teal hover:underline">
          Sign in
        </Link>
      </p>
    </div>
  )
}
