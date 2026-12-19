import { AlertCircle, CheckCircle2, FileStack, Play } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import FileDropzone from '@/components/resume/FileDropzone'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import { extractApiErrorMessage } from '@/services/api/client'
import { intelligenceService } from '@/services/resume/intelligenceService'

export default function BatchResumeUpload() {
  const navigate = useNavigate()
  const [title, setTitle] = useState('')
  const [jobDescription, setJobDescription] = useState('')
  const [files, setFiles] = useState<File[]>([])
  const [error, setError] = useState<string | null>(null)
  const [statusMessage, setStatusMessage] = useState<string | null>(null)
  const [rejected, setRejected] = useState<Array<{ filename: string; reason: string }>>([])
  const [isRunning, setIsRunning] = useState(false)

  const handleStartScreening = async () => {
    setError(null)
    setRejected([])
    if (title.trim().length < 2) {
      setError('Enter a job title or screening session name.')
      return
    }
    if (jobDescription.trim().length < 20) {
      setError('Paste a complete job description (at least 20 characters).')
      return
    }
    if (files.length === 0) {
      setError('Upload at least one candidate resume (PDF or DOCX).')
      return
    }

    setIsRunning(true)
    try {
      setStatusMessage('Creating screening session and parsing job requirements…')
      const batch = await intelligenceService.createBatch({
        title: title.trim(),
        job_title: title.trim(),
        raw_description: jobDescription.trim(),
      })

      setStatusMessage(`Uploading and parsing ${files.length} resume(s)…`)
      const uploadRes = await intelligenceService.uploadBatchResumes(batch.id, files)
      if (uploadRes.rejected.length > 0) {
        setRejected(uploadRes.rejected)
      }

      if (uploadRes.total_resumes === 0) {
        setError('No valid resumes could be accepted into this batch. Check the rejected list below.')
        return
      }

      setStatusMessage('Evaluating every candidate against the job description…')
      await intelligenceService.processBatch(batch.id, false)

      // Poll briefly until completed so recruiter lands on ready rankings
      for (let i = 0; i < 20; i++) {
        await new Promise((r) => setTimeout(r, 600))
        const st = await intelligenceService.getBatchStatus(batch.id)
        if (st.status.startsWith('completed') || st.status === 'failed') break
      }

      navigate(`/hr/batches/${batch.id}/ranking`)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Batch screening failed. Please try again.'))
    } finally {
      setIsRunning(false)
      setStatusMessage(null)
    }
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-teal">
          Batch Resume Screening
        </p>
        <h1 className="mt-1 font-display text-3xl font-semibold text-espresso">
          New Screening Session
        </h1>
        <p className="mt-1 max-w-2xl text-sm text-muted">
          Upload up to 50 candidate resumes (PDF/DOCX, max 10 MB each) against a single job
          description. Every candidate receives the same transparent scoring methodology.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {rejected.length > 0 && (
        <div className="rounded-2xl border border-warning/35 bg-warning/10 p-4 text-xs text-espresso">
          <p className="font-semibold">Some files were skipped:</p>
          <ul className="mt-1 list-disc space-y-0.5 pl-5">
            {rejected.map((r, idx) => (
              <li key={idx}>
                <strong>{r.filename}:</strong> {r.reason}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        <section className="editorial-panel space-y-4 rounded-3xl p-6 lg:col-span-6">
          <div className="flex items-center gap-2.5">
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-teal text-xs font-bold text-cream">
              1
            </span>
            <h2 className="font-heading text-xl text-espresso">Job Role &amp; Description</h2>
          </div>
          <EditorialInput
            label="Job Title / Batch Name"
            placeholder="e.g. Backend Engineer — Cohort Q1"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <div className="space-y-1.5">
            <label
              htmlFor="hr-jd-text"
              className="block text-xs font-semibold uppercase tracking-[0.12em] text-espresso/85"
            >
              Job Description
            </label>
            <textarea
              id="hr-jd-text"
              rows={9}
              placeholder="Paste required skills, preferred qualifications, experience expectations, and responsibilities…"
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              className="w-full rounded-2xl border border-border bg-cream px-4 py-3 text-sm leading-relaxed text-espresso placeholder:text-muted/65 focus:border-teal focus:outline-none focus:ring-2 focus:ring-teal/20"
            />
          </div>
        </section>

        <section className="editorial-panel rounded-3xl p-6 lg:col-span-6">
          <div className="flex items-center gap-2.5">
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-terracotta text-xs font-bold text-cream">
              2
            </span>
            <h2 className="font-heading text-xl text-espresso">Candidate Resumes</h2>
          </div>
          <p className="mt-1.5 text-xs text-muted">
            Select multiple PDF or DOCX files. Duplicate SHA-256 files are automatically skipped.
          </p>
          <div className="mt-4">
            <FileDropzone
              label="Drop multiple candidate resumes here"
              hint="PDF or DOCX · Max 10 MB per file · Up to 50 files"
              multiple
              files={files}
              onFilesChange={setFiles}
              onValidationError={setError}
              tone="teal"
            />
          </div>
        </section>
      </div>

      <section className="editorial-card flex flex-wrap items-center justify-between gap-4 rounded-3xl p-6">
        <div className="flex items-center gap-3 text-sm text-muted">
          {isRunning ? (
            <FileStack className="h-5 w-5 animate-pulse text-teal" />
          ) : (
            <CheckCircle2 className="h-5 w-5 text-teal" />
          )}
          <span>
            {statusMessage ?? `${files.length} resume(s) queued for hybrid screening against this JD.`}
          </span>
        </div>
        <EditorialButton
          variant="teal"
          isLoading={isRunning}
          loadingText="Screening…"
          onClick={handleStartScreening}
        >
          <Play className="h-4 w-4" />
          Start Batch Screening
        </EditorialButton>
      </section>
    </div>
  )
}
