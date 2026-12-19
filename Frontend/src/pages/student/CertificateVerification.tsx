import { AlertCircle, Award, ExternalLink } from 'lucide-react'
import { useEffect, useState } from 'react'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseCService } from '@/services/student/phaseCService'
import type { CertificateEvidenceItem } from '@/types/phaseC'

export default function CertificateVerification() {
  const [certs, setCerts] = useState<CertificateEvidenceItem[]>([])
  const [name, setName] = useState('')
  const [issuer, setIssuer] = useState('')
  const [issueDate, setIssueDate] = useState('')
  const [verificationUrl, setVerificationUrl] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [shareWithHr, setShareWithHr] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    phaseCService.listCertificates().then(setCerts).catch(() => {})
  }, [])

  const handleUpload = async () => {
    setError(null)
    if (!file || name.trim().length < 2) {
      setError('Provide a certificate name and upload a PDF, PNG, or JPG file.')
      return
    }
    setSubmitting(true)
    try {
      const form = new FormData()
      form.append('file', file)
      form.append('certificate_name', name.trim())
      if (issuer.trim()) form.append('issuer', issuer.trim())
      if (issueDate.trim()) form.append('issue_date', issueDate.trim())
      if (verificationUrl.trim()) form.append('verification_url', verificationUrl.trim())
      form.append('shared_with_hr', String(shareWithHr))
      const saved = await phaseCService.uploadCertificate(form)
      setCerts((prev) => [saved, ...prev])
      setName('')
      setIssuer('')
      setIssueDate('')
      setVerificationUrl('')
      setFile(null)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Certificate upload failed.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <p className="font-accent text-2xl text-terracotta">Credentials</p>
        <h1 className="font-display text-3xl font-semibold text-espresso">Certificate Evidence</h1>
        <p className="mt-1 max-w-2xl text-sm text-muted">
          Upload certificates as supporting evidence. Uploaded files are clearly marked as
          unconfirmed until verified through an official issuer source.
        </p>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <section className="editorial-panel space-y-4 rounded-3xl p-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <EditorialInput label="Certificate Title" value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. AWS Cloud Practitioner" />
          <EditorialInput label="Issuing Organization" value={issuer} onChange={(e) => setIssuer(e.target.value)} placeholder="e.g. Amazon Web Services" />
          <EditorialInput label="Issue Date (Optional)" value={issueDate} onChange={(e) => setIssueDate(e.target.value)} placeholder="e.g. 2026-08" />
          <EditorialInput label="Public Verification URL (Optional)" value={verificationUrl} onChange={(e) => setVerificationUrl(e.target.value)} placeholder="https://..." />
        </div>
        <div className="space-y-1.5">
          <label htmlFor="cert-file" className="block text-xs font-semibold uppercase tracking-[0.12em] text-espresso/85">
            Certificate File (PDF, PNG, JPG — max 5 MB)
          </label>
          <input
            id="cert-file"
            type="file"
            accept=".pdf,.png,.jpg,.jpeg"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="w-full rounded-2xl border border-border bg-cream px-4 py-2.5 text-sm text-espresso"
          />
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-muted">
            <input type="checkbox" checked={shareWithHr} onChange={(e) => setShareWithHr(e.target.checked)} className="h-4 w-4 accent-teal" />
            Share certificate metadata with HR recruiters
          </label>
          <EditorialButton variant="terracotta" isLoading={submitting} loadingText="Uploading…" onClick={handleUpload}>
            <Award className="h-4 w-4" />
            Upload Certificate
          </EditorialButton>
        </div>
      </section>

      <div className="grid gap-4 md:grid-cols-2">
        {certs.map((c) => (
          <div key={c.id} className="editorial-card rounded-3xl p-5">
            <h2 className="font-heading text-xl text-espresso">{c.certificate_name}</h2>
            <p className="text-xs text-muted">{c.issuer ?? 'Issuer not specified'} {c.issue_date ? `· ${c.issue_date}` : ''}</p>
            <span className="mt-2 inline-block rounded-full bg-warning/15 px-2.5 py-0.5 text-[11px] font-semibold capitalize text-warning">
              {c.verification_status.replace(/_/g, ' ')}
            </span>
            {c.verification_url && (
              <a href={c.verification_url} target="_blank" rel="noreferrer" className="mt-2 block text-xs font-semibold text-teal hover:underline">
                View Verification Link <ExternalLink className="inline h-3 w-3" />
              </a>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
