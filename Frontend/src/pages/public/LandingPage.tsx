import {
  ArrowRight,
  Briefcase,
  CheckCircle2,
  Code2,
  Compass,
  FileCheck2,
  GitBranch,
  GraduationCap,
  ShieldCheck,
  Sparkles,
  Users,
  Video,
} from 'lucide-react'
import { Link } from 'react-router-dom'

const highlights = [
  {
    icon: FileCheck2,
    title: 'Explainable Match Scores',
    description:
      'Every compatibility score comes with section-level proof—separating resume quality, job alignment, and supporting evidence.',
  },
  {
    icon: GitBranch,
    title: 'Verified Skill & Project Proof',
    description:
      'Connect public repositories, live project links, and certificates so real work stands out beyond bullet points.',
  },
  {
    icon: Code2,
    title: 'Assessments & Live Interviews',
    description:
      'Schedule interviews, run coding challenges, and review structured feedback inside one calm, unified workspace.',
  },
]

const workflowSteps = [
  {
    step: '01',
    title: 'Build your profile',
    description:
      'Students upload their resume and evidence; hiring teams publish clear roles with required and preferred skills.',
  },
  {
    step: '02',
    title: 'Review transparent fit',
    description:
      'Understand matched skills, missing qualifications, and actionable improvements—without black-box rejections.',
  },
  {
    step: '03',
    title: 'Verify through craft',
    description:
      'Close skill gaps with personalized learning roadmaps, coding assessments, and consent-based live interviews.',
  },
  {
    step: '04',
    title: 'Decide with confidence',
    description:
      'Track every stage from application to final offer with clear status timelines, notes, and hiring insights.',
  },
]

export default function LandingPage() {
  return (
    <div className="animate-fade-in space-y-16">
      {/* Hero */}
      <section className="editorial-panel relative overflow-hidden rounded-[2.25rem] p-9 sm:p-14">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-16 -top-16 h-72 w-72 rounded-[55%_45%_42%_58%/48%_56%_44%_52%] bg-beige/80"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-20 right-24 h-44 w-44 rounded-full bg-terracotta/10"
        />
        <div className="relative grid items-center gap-10 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <p className="font-accent text-2xl text-terracotta">Career readiness, verified.</p>
            <h1 className="mt-2 font-display text-5xl font-semibold leading-[1.08] tracking-tight text-espresso sm:text-6xl">
              Where proven craft meets thoughtful hiring.
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-muted sm:text-lg">
              VerityHire brings students and recruitment teams together on one evidence-first
              platform—turning resumes, projects, coding assessments, and interviews into clear,
              fair hiring decisions.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to="/register"
                className="inline-flex items-center gap-2 rounded-full bg-terracotta px-7 py-3 text-sm font-semibold text-cream transition hover:bg-terracotta-dark"
              >
                Get Started Free
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/features"
                className="rounded-full border border-border bg-cream px-6 py-3 text-sm font-semibold text-espresso transition hover:bg-beige/60"
              >
                Explore Features
              </Link>
            </div>
            <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-xs font-medium text-muted">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-teal" />
                Explainable AI feedback
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-teal" />
                Consent-first verification
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-teal" />
                Human hiring decisions
              </span>
            </div>
          </div>

          {/* Editorial visual snapshot */}
          <div className="grid gap-4 lg:col-span-5">
            <div className="rounded-3xl border border-border/80 bg-ivory/90 p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-semibold uppercase tracking-[0.16em] text-terracotta">
                  For Students
                </span>
                <GraduationCap className="h-4 w-4 text-terracotta" />
              </div>
              <p className="mt-2 font-heading text-xl text-espresso">
                Stand out with real proof, not guesswork.
              </p>
              <p className="mt-1.5 text-sm text-muted">
                Analyze resumes against target roles, close skill gaps, verify projects, and apply
                with confidence.
              </p>
            </div>

            <div className="rounded-3xl bg-teal p-5 text-cream shadow-sm">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-semibold uppercase tracking-[0.16em] text-beige">
                  For Hiring Teams
                </span>
                <Briefcase className="h-4 w-4 text-beige" />
              </div>
              <p className="mt-2 font-heading text-xl text-cream">
                Screen fairly and move great talent faster.
              </p>
              <p className="mt-1.5 text-sm text-cream/80">
                Publish roles, compare candidates side by side, run assessments, host interviews,
                and manage offers in one place.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Core Pillars */}
      <section className="space-y-8">
        <div className="max-w-2xl">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-teal">
            Why VerityHire
          </p>
          <h2 className="mt-2 font-display text-3xl font-semibold text-espresso sm:text-4xl">
            Hiring intelligence built for clarity and trust.
          </h2>
        </div>

        <div className="grid gap-5 md:grid-cols-3">
          {highlights.map(({ icon: Icon, title, description }) => (
            <article key={title} className="editorial-card rounded-3xl p-7">
              <span className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-terracotta/10 text-terracotta">
                <Icon className="h-5 w-5" />
              </span>
              <h3 className="mt-4 font-heading text-xl text-espresso">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{description}</p>
            </article>
          ))}
        </div>
      </section>

      {/* Two Portals Showcase */}
      <section className="grid gap-6 lg:grid-cols-2">
        <article className="editorial-card rounded-[2rem] p-8 sm:p-10">
          <span className="inline-flex items-center gap-2 rounded-full bg-terracotta/10 px-3.5 py-1 text-xs font-semibold text-terracotta">
            <Compass className="h-3.5 w-3.5" />
            Student Studio
          </span>
          <h2 className="mt-4 font-display text-3xl font-semibold text-espresso">
            Your complete career readiness workspace.
          </h2>
          <ul className="mt-5 space-y-3 text-sm text-muted">
            <li className="flex items-start gap-2.5">
              <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-terracotta" />
              <span>Instant resume quality scoring, formatting insights, and grounded bullet improvements</span>
            </li>
            <li className="flex items-start gap-2.5">
              <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-terracotta" />
              <span>Skill gap breakdowns paired with tailored weekly learning roadmaps</span>
            </li>
            <li className="flex items-start gap-2.5">
              <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-terracotta" />
              <span>Job discovery, bookmarks, application tracking, coding assessments, and offer decisions</span>
            </li>
          </ul>
          <Link
            to="/register/student"
            className="mt-7 inline-flex items-center gap-2 rounded-full bg-terracotta px-6 py-2.5 text-sm font-semibold text-cream transition hover:bg-terracotta-dark"
          >
            Join as a Student
            <ArrowRight className="h-4 w-4" />
          </Link>
        </article>

        <article className="rounded-[2rem] bg-teal p-8 text-cream shadow-sm sm:p-10">
          <span className="inline-flex items-center gap-2 rounded-full bg-cream/15 px-3.5 py-1 text-xs font-semibold text-beige">
            <Users className="h-3.5 w-3.5" />
            Recruitment Command
          </span>
          <h2 className="mt-4 font-display text-3xl font-semibold text-cream">
            Structured hiring from job post to accepted offer.
          </h2>
          <ul className="mt-5 space-y-3 text-sm text-cream/85">
            <li className="flex items-start gap-2.5">
              <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-beige" />
              <span>Batch resume screening, side-by-side candidate comparisons, and exportable reports</span>
            </li>
            <li className="flex items-start gap-2.5">
              <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-beige" />
              <span>Visual 10-stage recruitment pipeline with audit history and internal team notes</span>
            </li>
            <li className="flex items-start gap-2.5">
              <Video className="mt-0.5 h-4 w-4 shrink-0 text-beige" />
              <span>Built-in interview scheduling, live video rooms, coding tests, hiring analytics, and offers</span>
            </li>
          </ul>
          <Link
            to="/register/hr"
            className="mt-7 inline-flex items-center gap-2 rounded-full bg-cream px-6 py-2.5 text-sm font-semibold text-teal transition hover:bg-ivory"
          >
            Join as HR / Recruiter
            <ArrowRight className="h-4 w-4" />
          </Link>
        </article>
      </section>

      {/* How It Works */}
      <section className="space-y-8">
        <div className="text-center">
          <p className="font-accent text-2xl text-terracotta">Simple &amp; transparent</p>
          <h2 className="mt-1 font-display text-3xl font-semibold text-espresso sm:text-4xl">
            How VerityHire works
          </h2>
        </div>

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {workflowSteps.map((item) => (
            <div key={item.step} className="editorial-card rounded-3xl p-6">
              <span className="font-display text-3xl font-semibold text-terracotta/80">
                {item.step}
              </span>
              <h3 className="mt-3 font-heading text-lg text-espresso">{item.title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-muted">{item.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Bottom CTA */}
      <section className="editorial-panel rounded-[2.25rem] p-10 text-center sm:p-14">
        <h2 className="font-display text-3xl font-semibold text-espresso sm:text-4xl">
          Ready to experience evidence-first hiring?
        </h2>
        <p className="mx-auto mt-3 max-w-xl text-sm leading-relaxed text-muted sm:text-base">
          Create your free Student or HR workspace in under a minute and explore a calmer, fairer
          way to match talent with opportunity.
        </p>
        <div className="mt-7 flex flex-wrap justify-center gap-3">
          <Link
            to="/register"
            className="inline-flex items-center gap-2 rounded-full bg-terracotta px-7 py-3 text-sm font-semibold text-cream transition hover:bg-terracotta-dark"
          >
            Create Your Account
            <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            to="/contact"
            className="rounded-full border border-border bg-cream px-6 py-3 text-sm font-semibold text-espresso transition hover:bg-beige/60"
          >
            Talk to Us
          </Link>
        </div>
      </section>
    </div>
  )
}
