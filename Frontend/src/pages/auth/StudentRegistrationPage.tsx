import { zodResolver } from '@hookform/resolvers/zod'
import { AlertCircle, ArrowLeft, GraduationCap } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import { useAuth } from '@/context/AuthContext'
import {
  studentRegisterSchema,
  type StudentRegisterFormValues,
} from '@/features/authentication/validationSchemas'
import { extractApiErrorMessage } from '@/services/api/client'

export default function StudentRegistrationPage() {
  const { registerStudent } = useAuth()
  const navigate = useNavigate()
  const [serverError, setServerError] = useState<string | null>(null)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<StudentRegisterFormValues>({
    resolver: zodResolver(studentRegisterSchema),
    defaultValues: {
      full_name: '',
      email: '',
      password: '',
      confirm_password: '',
      university_name: '',
      degree: '',
      department: '',
      graduation_year: new Date().getFullYear() + 1,
    },
  })

  const onSubmit = async (values: StudentRegisterFormValues) => {
    setServerError(null)
    try {
      await registerStudent(values)
      navigate('/student/dashboard', { replace: true })
    } catch (err) {
      setServerError(extractApiErrorMessage(err, 'Unable to create student account.'))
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
        <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-terracotta text-cream">
          <GraduationCap className="h-5 w-5" />
        </div>
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-terracotta">
            Student Account
          </p>
          <h1 className="font-display text-3xl font-semibold text-espresso">
            Create your career studio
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
            placeholder="Aanya Kulkarni"
            error={errors.full_name?.message}
            {...register('full_name')}
          />
          <EditorialInput
            label="Email Address"
            type="email"
            autoComplete="email"
            placeholder="aanya@university.edu"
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
          <p className="mb-4 font-heading text-xl text-espresso">Academic Profile</p>
          <div className="grid gap-4 sm:grid-cols-2">
            <EditorialInput
              label="University / College"
              placeholder="e.g. Pune Institute of Technology"
              error={errors.university_name?.message}
              {...register('university_name')}
            />
            <EditorialInput
              label="Degree"
              placeholder="e.g. B.Tech / B.Sc / M.S."
              error={errors.degree?.message}
              {...register('degree')}
            />
            <EditorialInput
              label="Department"
              placeholder="e.g. Computer Science"
              error={errors.department?.message}
              {...register('department')}
            />
            <EditorialInput
              label="Graduation Year"
              type="number"
              placeholder="2027"
              error={errors.graduation_year?.message}
              {...register('graduation_year', { valueAsNumber: true })}
            />
          </div>
        </div>

        <EditorialButton
          type="submit"
          variant="terracotta"
          fullWidth
          isLoading={isSubmitting}
          loadingText="Creating student account…"
        >
          Create Student Account
        </EditorialButton>
      </form>

      <p className="mt-6 text-center text-sm text-muted">
        Already registered?{' '}
        <Link to="/login" className="font-semibold text-terracotta hover:underline">
          Sign in
        </Link>
      </p>
    </div>
  )
}
