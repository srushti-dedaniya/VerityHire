import {
  ArrowRight,
  BarChart3,
  BookOpen,
  CalendarClock,
  Code2,
  Compass,
  FileSearch,
  Gift,
  GitBranch,
  Layers,
  ShieldCheck,
  Sparkles,
  Video,
} from 'lucide-react'
import { Link } from 'react-router-dom'

const studentFeatures = [
  {
    icon: FileSearch,
    title: 'Resume Intelligence & Quality Score',
    description:
      'Upload PDF or DOCX resumes to receive separate compatibility, formatting quality, and evidence coverage scores with line-level proof.',
  },
  {
    icon: Sparkles,
    title: 'Grounded Resume Improvements',
    description:
      'Strengthen weak bullet points and unclear sections without ever inventing fake achievements or metrics.',
  },
  {
    icon: Compass,
    title: 'Skill Gap Analysis',
    description:
      'See strong, demonstrated, mentioned, partially matched, and missing skills relative to your target job description.',
  },
  {
    icon: GitBranch,
    title: 'Project, GitHub & Certificate Evidence',
    description:
      'Showcase public repositories, live project links, and certificates inside a private Evidence Vault where you control what is shared.',
  },
  {
    icon: BookOpen,
    title: 'Personalized Learning Roadmaps',
    description:
      'Follow tailored weekly study milestones and curated resources built directly around your skill gaps and daily schedule.',
  },
  {
    icon: Code2,
    title: 'Job Discovery, Tests & Offers',
    description:
      'Search and bookmark roles, track every application update, complete coding assessments, join interviews, and respond to offers.',
  },
]

const hrFeatures = [
  {
    icon: Layers,
    title: 'Batch Resume Screening',
    description:
      'Upload multiple candidate resumes against a single job description and review structured, explainable rankings side by side.',
  },
  {
    icon: ShieldCheck,
    title: 'Consent-Based Evidence Review',
    description:
      'Inspect supporting project links, repository context, and certificates that candidates explicitly choose to share with your team.',
  },
  {
    icon: BarChart3,
    title: '10-Stage Recruitment Pipeline',
    description:
      'Move applicants smoothly across Applied, Shortlisted, Assessment, Interview, Selected, and Offer stages with a full audit timeline.',
  },
  {
    icon: CalendarClock,
    title: 'Conflict-Free Interview Scheduling',
    description:
      'Coordinate technical, HR, and project interviews inside VerityHire with automatic overlap protection and candidate invitations.',
  },
  {
    icon: Video,
    title: 'Live Video Rooms & Coding Challenges',
    description:
      'Create role-relevant coding assessments, host built-in video interviews, and capture structured content-focused feedback.',
  },
  {
    icon: Gift,
    title: 'Hiring Analytics & Offer Management',
    description:
      'Track conversion funnels, time in stage, completion rates, and manage draft, sent, accepted, or declined offers in one place.',
  },
]

export default function FeaturesPage() {
  return (
    <div className="animate-fade-in space-y-14">
      <section className="editorial-panel rounded-[2.25rem] p-9 sm:p-12">
        <p className="font-accent text-2xl text-terracotta">Platform capabilities</p>
        <h1 className="mt-2 font-display text-4xl font-semibold text-espresso sm:text-5xl">
          Everything needed for fair, evidence-first hiring.
        </h1>
        <p className="mt-4 max-w-2xl text-base leading-relaxed text-muted">
          From a student&apos;s very first resume review to a recruitment team&apos;s final offer
          letter, VerityHire connects every step into one coherent experience.
        </p>
      </section>

      <section className="space-y-6">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-terracotta">
            Student Studio
          </p>
          <h2 className="mt-1 font-display text-3xl font-semibold text-espresso">
            Built to turn potential into proof.
          </h2>
        </div>
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {studentFeatures.map(({ icon: Icon, title, description }) => (
            <article key={title} className="editorial-card rounded-3xl p-6">
              <span className="inline-flex h-10 w-10 items-center justify-center rounded-2xl bg-terracotta/10 text-terracotta">
                <Icon className="h-5 w-5" />
              </span>
              <h3 className="mt-4 font-heading text-lg text-espresso">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{description}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="space-y-6">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-teal">
            Recruitment Command
          </p>
          <h2 className="mt-1 font-display text-3xl font-semibold text-espresso">
            Built for structured, transparent hiring teams.
          </h2>
        </div>
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {hrFeatures.map(({ icon: Icon, title, description }) => (
            <article key={title} className="editorial-card rounded-3xl p-6">
              <span className="inline-flex h-10 w-10 items-center justify-center rounded-2xl bg-teal/10 text-teal">
                <Icon className="h-5 w-5" />
              </span>
              <h3 className="mt-4 font-heading text-lg text-espresso">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{description}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="editorial-panel flex flex-wrap items-center justify-between gap-6 rounded-[2rem] p-8 sm:p-10">
        <div className="max-w-xl">
          <h2 className="font-display text-2xl font-semibold text-espresso sm:text-3xl">
            See both portals in action.
          </h2>
          <p className="mt-2 text-sm text-muted">
            Sign up as a Student or HR recruiter to start exploring right away.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link
            to="/register/student"
            className="inline-flex items-center gap-2 rounded-full bg-terracotta px-6 py-2.5 text-sm font-semibold text-cream transition hover:bg-terracotta-dark"
          >
            Start as Student
            <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            to="/register/hr"
            className="rounded-full bg-teal px-6 py-2.5 text-sm font-semibold text-cream transition hover:bg-teal-dark"
          >
            Start as HR
          </Link>
        </div>
      </section>
    </div>
  )
}
