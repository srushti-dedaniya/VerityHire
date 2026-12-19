import { AlertCircle, ExternalLink, Globe } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseCService } from '@/services/student/phaseCService'
import type { ProjectEvidenceItem } from '@/types/phaseC'

export default function ProjectVerification() {
  const [projects, setProjects] = useState<ProjectEvidenceItem[]>([])
  const [projectTitle, setProjectTitle] = useState('')
  const [projectUrl, setProjectUrl] = useState('')
  const [shareWithHr, setShareWithHr] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    phaseCService.listProjects().then(setProjects).catch(() => {})
  }, [])

  const handleVerify = async () => {
    setError(null)
    if (!projectUrl.trim().startsWith('http')) {
      setError('Enter a valid https:// project or portfolio URL.')
      return
    }
    setSubmitting(true)
    try {
      const saved = await phaseCService.verifyProjectURL({
        project_url: projectUrl.trim(),
        project_title: projectTitle.trim() || undefined,
        shared_with_hr: shareWithHr,
      })
      setProjects((prev) => [saved, ...prev])
      setProjectTitle('')
      setProjectUrl('')
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Project URL verification failed.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-accent text-2xl text-terracotta">Live Proof</p>
          <h1 className="font-display text-3xl font-semibold text-espresso">
            Project URL Verification
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-muted">
            Submit live deployments, portfolios, or API docs. Requests are SSRF-protected and check
            reachability &amp; metadata only — deployment functionality is not auto-tested.
          </p>
        </div>
        <Link to="/student/certificates" className="rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso">
          Upload Certificates →
        </Link>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <section className="editorial-panel space-y-4 rounded-3xl p-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <EditorialInput
            label="Project Title (Optional)"
            placeholder="e.g. VerityHire Portfolio Demo"
            value={projectTitle}
            onChange={(e) => setProjectTitle(e.target.value)}
          />
          <EditorialInput
            label="Live Project URL"
            placeholder="https://your-project.example.com"
            value={projectUrl}
            onChange={(e) => setProjectUrl(e.target.value)}
          />
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-muted">
            <input type="checkbox" checked={shareWithHr} onChange={(e) => setShareWithHr(e.target.checked)} className="h-4 w-4 accent-teal" />
            Share with HR recruiters
          </label>
          <EditorialButton variant="teal" isLoading={submitting} loadingText="Checking URL…" onClick={handleVerify}>
            <Globe className="h-4 w-4" />
            Verify Project URL
          </EditorialButton>
        </div>
      </section>

      <div className="space-y-3">
        {projects.map((p) => (
          <div key={p.id} className="editorial-card rounded-3xl p-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="font-heading text-lg text-espresso">{p.project_title ?? p.project_url}</h2>
                <a href={p.project_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs text-teal hover:underline">
                  {p.project_url} <ExternalLink className="h-3 w-3" />
                </a>
              </div>
              <span className="rounded-full bg-ivory px-3 py-1 text-[11px] font-semibold capitalize text-espresso">
                {p.verification_status.replace(/_/g, ' ')}
              </span>
            </div>
            {p.extracted_information?.note && (
              <p className="mt-2 text-xs text-muted">{p.extracted_information.note}</p>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
