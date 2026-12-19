import { ArrowRight, BriefcaseBusiness, GraduationCap } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function RoleSelectionPage() {
  return (
    <section className="animate-fade-in w-full max-w-4xl py-4">
      <div className="text-center">
        <p className="font-accent text-2xl text-terracotta">Begin your chapter</p>
        <h1 className="mt-2 font-display text-4xl font-semibold text-espresso sm:text-5xl">
          How will you use VerityHire?
        </h1>
        <p className="mx-auto mt-3 max-w-xl text-sm leading-relaxed text-muted sm:text-base">
          Choose the workspace tailored to your goals. Both paths share a secure identity layer
          with dedicated dashboards and permissions.
        </p>
      </div>

      <div className="mt-10 grid gap-6 md:grid-cols-2">
        {/* Student Option */}
        <div className="editorial-panel group relative flex flex-col overflow-hidden rounded-[2rem] p-8 transition hover:-translate-y-1">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute -right-10 -top-10 h-32 w-32 rounded-full bg-terracotta/10 transition group-hover:scale-110"
          />
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-terracotta text-cream shadow-sm">
            <GraduationCap className="h-7 w-7" />
          </div>
          <p className="mt-6 text-xs font-semibold uppercase tracking-[0.16em] text-terracotta">
            For Candidates &amp; Graduates
          </p>
          <h2 className="mt-1.5 font-heading text-3xl text-espresso">Join as a Student</h2>
          <p className="mt-3 text-sm leading-relaxed text-muted">
            Elevate your resume, verify your projects and technical skills, prepare for interviews,
            and track applications with clear readiness feedback.
          </p>
          <ul className="mt-5 space-y-2 text-xs text-espresso/85">
            <li>• Resume analysis &amp; JD matching workspace</li>
            <li>• Project &amp; skill evidence verification</li>
            <li>• Personal coding assessments &amp; interview prep</li>
          </ul>
          <Link
            to="/register/student"
            className="mt-8 inline-flex items-center justify-center gap-2 rounded-full bg-terracotta px-6 py-3 text-sm font-semibold text-cream transition hover:bg-terracotta-dark"
          >
            Continue as Student
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {/* HR Option */}
        <div className="editorial-panel group relative flex flex-col overflow-hidden rounded-[2rem] p-8 transition hover:-translate-y-1">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute -right-10 -top-10 h-32 w-32 rounded-full bg-teal/10 transition group-hover:scale-110"
          />
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-teal text-cream shadow-sm">
            <BriefcaseBusiness className="h-7 w-7" />
          </div>
          <p className="mt-6 text-xs font-semibold uppercase tracking-[0.16em] text-teal">
            For Talent Teams &amp; Companies
          </p>
          <h2 className="mt-1.5 font-heading text-3xl text-espresso">
            Join as an HR / Recruiter
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-muted">
            Manage open roles, screen resume batches intelligently, review verified candidate
            evidence, and coordinate structured technical interviews.
          </p>
          <ul className="mt-5 space-y-2 text-xs text-espresso/85">
            <li>• Company profile &amp; role pipeline management</li>
            <li>• Batch screening &amp; candidate comparison</li>
            <li>• Evidence reports &amp; interview scheduling</li>
          </ul>
          <Link
            to="/register/hr"
            className="mt-8 inline-flex items-center justify-center gap-2 rounded-full bg-teal px-6 py-3 text-sm font-semibold text-cream transition hover:bg-teal-dark"
          >
            Continue as HR / Recruiter
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>

      <p className="mt-8 text-center text-sm text-muted">
        Already have an account?{' '}
        <Link to="/login" className="font-semibold text-espresso underline-offset-4 hover:underline">
          Sign in here
        </Link>
      </p>
    </section>
  )
}
