import { ArrowLeft, ExternalLink } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { phaseCService } from '@/services/student/phaseCService'
import type { LearningResource, ProficiencyEstimate } from '@/types/phaseC'

interface SkillDetailPayload {
  skill_name: string
  proficiency: ProficiencyEstimate
  evidence: {
    resume_status: string
    resume_evidence: string | null
    github_repos: Array<{ id: string; name: string; url: string; status: string }>
    project_urls: Array<{ id: string; title: string; url: string; status: string }>
    certificates: Array<{ id: string; name: string; issuer: string | null; status: string }>
  }
  related_skills: string[]
  resources: LearningResource[]
}

export default function SkillDetails() {
  const { skillName = '' } = useParams<{ skillName: string }>()
  const [data, setData] = useState<SkillDetailPayload | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    phaseCService
      .getSkillDetails(skillName)
      .then(setData)
      .finally(() => setLoading(false))
  }, [skillName])

  if (loading || !data) return <FullPageLoader message="Inspecting skill evidence…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <Link to="/student/skill-gap" className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.14em] text-muted hover:text-espresso">
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Skill Gaps
        </Link>
        <h1 className="mt-2 font-display text-4xl font-semibold text-espresso">{data.skill_name}</h1>
        <p className="mt-1 text-sm text-muted">
          Estimated level: <strong className="text-terracotta">{data.proficiency.level}</strong> ·
          Confidence: {Math.round(data.proficiency.confidence * 100)}%
        </p>
      </div>

      <section className="editorial-panel rounded-3xl p-6">
        <h2 className="font-heading text-xl text-espresso">Proficiency Reasoning</h2>
        <p className="mt-2 text-sm text-espresso">{data.proficiency.reasoning}</p>
        <p className="mt-2 text-xs text-muted">Missing context: {data.proficiency.missing_information}</p>
      </section>

      <div className="grid gap-5 md:grid-cols-2">
        <section className="editorial-card rounded-3xl p-6">
          <h2 className="font-heading text-xl text-teal">Supporting Evidence</h2>
          <div className="mt-3 space-y-2.5 text-sm">
            <p><strong>Resume status:</strong> {data.evidence.resume_status.replace(/_/g, ' ')}</p>
            {data.evidence.resume_evidence && (
              <p className="rounded-xl bg-ivory p-3 text-xs italic">“{data.evidence.resume_evidence}”</p>
            )}
            <p><strong>GitHub repos:</strong> {data.evidence.github_repos.length}</p>
            <p><strong>Project URLs:</strong> {data.evidence.project_urls.length}</p>
            <p><strong>Certificates:</strong> {data.evidence.certificates.length}</p>
          </div>
        </section>

        <section className="editorial-card rounded-3xl p-6">
          <h2 className="font-heading text-xl text-espresso">Verified Learning Resources</h2>
          <ul className="mt-3 space-y-2.5 text-sm">
            {data.resources.map((res, idx) => (
              <li key={idx} className="rounded-2xl bg-ivory/80 p-3.5">
                <p className="font-semibold text-espresso">{res.title}</p>
                <p className="text-xs text-muted">
                  {res.provider} · {res.cost} · {res.verified_resource ? 'Verified official link' : 'Suggested study step'}
                </p>
                {res.url && (
                  <a
                    href={res.url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-1.5 inline-flex items-center gap-1 text-xs font-semibold text-teal hover:underline"
                  >
                    Open resource <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  )
}
