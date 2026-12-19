import { ArrowRight, Eye, HeartHandshake, Scale, Shield } from 'lucide-react'
import { Link } from 'react-router-dom'

const principles = [
  {
    icon: Eye,
    title: 'Explainability Over Black Boxes',
    description:
      'Every match indicator and evaluation highlights the exact evidence behind it. Neither candidates nor recruiters are ever asked to trust a mysterious number.',
  },
  {
    icon: Scale,
    title: 'Fairness & Human Oversight',
    description:
      'VerityHire never automatically rejects candidates based on an automated score. People remain in control of every shortlisting, interview, and hiring decision.',
  },
  {
    icon: Shield,
    title: 'Consent & Privacy First',
    description:
      'Students control which projects and repositories they share. Interviews are recorded only with explicit consent, and personal data stays strictly private.',
  },
  {
    icon: HeartHandshake,
    title: 'Growth, Not Gatekeeping',
    description:
      'Hiring tools should help people improve. Instead of silent rejection emails, VerityHire equips learners with skill-gap clarity and practical roadmaps.',
  },
]

export default function AboutPage() {
  return (
    <div className="animate-fade-in space-y-14">
      <section className="editorial-panel rounded-[2.25rem] p-9 sm:p-14">
        <p className="font-accent text-2xl text-terracotta">Our story</p>
        <h1 className="mt-2 max-w-3xl font-display text-4xl font-semibold leading-tight text-espresso sm:text-5xl">
          Making early-career hiring calmer, clearer, and genuinely merit-based.
        </h1>
        <p className="mt-5 max-w-2xl text-base leading-relaxed text-muted">
          Too many talented students are filtered out by rigid keyword scanners, while recruitment
          teams drown in hundreds of resumes that all look the same. VerityHire was designed to
          bridge that gap—pairing transparent career readiness tools with structured, respectful
          hiring workflows.
        </p>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <article className="editorial-card rounded-3xl p-8">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-terracotta">
            Our Mission
          </p>
          <h2 className="mt-2 font-heading text-2xl text-espresso">
            Empower candidates to prove what they can build.
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-muted">
            Degrees and buzzwords tell only part of the story. We help emerging talent translate
            their coursework, side projects, repositories, and hands-on skills into verifiable,
            role-relevant evidence that recruiters can evaluate fairly.
          </p>
        </article>

        <article className="rounded-3xl bg-teal p-8 text-cream shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-beige">
            Our Promise to Teams
          </p>
          <h2 className="mt-2 font-heading text-2xl text-cream">
            Less busywork. Better hiring conversations.
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-cream/85">
            From job publishing and batch screening to assessments, video interviews, analytics,
            and offers, teams spend less time juggling spreadsheets and more time connecting with
            capable people.
          </p>
        </article>
      </section>

      <section className="space-y-6">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-teal">
            Responsible Intelligence Principles
          </p>
          <h2 className="mt-1 font-display text-3xl font-semibold text-espresso">
            How we think about trust and AI.
          </h2>
        </div>

        <div className="grid gap-5 md:grid-cols-2">
          {principles.map(({ icon: Icon, title, description }) => (
            <article key={title} className="editorial-card rounded-3xl p-7">
              <span className="inline-flex h-10 w-10 items-center justify-center rounded-2xl bg-beige/70 text-espresso">
                <Icon className="h-5 w-5" />
              </span>
              <h3 className="mt-4 font-heading text-xl text-espresso">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{description}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="editorial-panel rounded-[2rem] p-9 text-center">
        <h2 className="font-display text-3xl font-semibold text-espresso">
          Want to partner or learn more?
        </h2>
        <p className="mx-auto mt-2 max-w-lg text-sm text-muted">
          Whether you represent a university career cell or a growing hiring team, we would love to
          hear from you.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <Link
            to="/contact"
            className="inline-flex items-center gap-2 rounded-full bg-terracotta px-6 py-2.5 text-sm font-semibold text-cream transition hover:bg-terracotta-dark"
          >
            Contact Us
            <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            to="/features"
            className="rounded-full border border-border bg-cream px-6 py-2.5 text-sm font-semibold text-espresso transition hover:bg-beige/60"
          >
            Explore Features
          </Link>
        </div>
      </section>
    </div>
  )
}
