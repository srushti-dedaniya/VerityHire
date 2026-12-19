import { AlertCircle, ArrowRight, FileUp, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import FileDropzone from '@/components/resume/FileDropzone'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import { extractApiErrorMessage } from '@/services/api/client'
import { intelligenceService } from '@/services/resume/intelligenceService'

export default function ResumeAnalyzer() {
  const navigate = useNavigate()
  const [resumeFiles, setResumeFiles] = useState<File[]>([])
  const [jdMode, setJdMode] = useState<'paste' | 'upload'>('paste')
  const [jobTitle, setJobTitle] = useState('')
  const [jdText, setJdText] = useState('')
  const [jdFiles, setJdFiles] = useState<File[]>([])
  const [uploadProgress, setUploadProgress] = useState(0)
  const [stage, setStage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  const handleAnalyze = async () => {
    setError(null)
    if (resumeFiles.length === 0) {
      setError('Upload your resume (PDF or DOCX) to run analysis.')
      return
    }
    if (jdMode === 'paste' && jdText.trim().length < 20) {
      setError('Paste a job description (at least 20 characters) for accurate matching.')
      return
    }
    if (jdMode === 'upload' && jdFiles.length === 0) {
      setError('Upload a job description PDF/DOCX file or switch to Paste JD.')
      return
    }

    setIsSubmitting(true)
    setUploadProgress(0)
    try {
      setStage('Uploading and parsing your resume securely…')
      const uploaded = await intelligenceService.uploadResume(resumeFiles[0], setUploadProgress)

      if (uploaded.parsing_status === 'failed') {
        throw new Error(uploaded.parsing_error || 'Resume parsing failed.')
      }

      let finalJdText = jdText.trim()
      if (jdMode === 'upload') {
        setStage('Extracting requirements from the job description file…')
        const parsedFile = await intelligenceService.parseJDFile(jdFiles[0], jobTitle || undefined)
        finalJdText = parsedFile.raw_description
      }

      setStage('Running hybrid matching, evidence mapping, and formatting checks…')
      const analysis = await intelligenceService.runStudentAnalysis({
        resume_id: uploaded.id,
        job_title: jobTitle.trim() || undefined,
        job_description_text: finalJdText,
      })

      navigate(`/student/analysis/${analysis.id}`)
    } catch (err) {
      const msg = err instanceof Error && !('isAxiosError' in err)
        ? err.message
        : extractApiErrorMessage(err, 'Unable to complete resume analysis.')
      setError(msg)
    } finally {
      setIsSubmitting(false)
      setStage(null)
    }
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-accent text-2xl text-terracotta">Career Intelligence</p>
          <h1 className="font-display text-3xl font-semibold text-espresso sm:text-4xl">
            Resume Analyzer &amp; JD Matcher
          </h1>
          <p className="mt-1.5 max-w-2xl text-sm text-muted">
            Upload your resume and a target job description. VerityHire computes separate Job
            Compatibility, Resume Quality, and Evidence Coverage scores with verbatim proof.
          </p>
        </div>
        <Link
          to="/student/history"
          className="inline-flex items-center gap-1.5 rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso transition hover:bg-beige/60"
        >
          View History
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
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

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Step 1: Resume Upload */}
        <section className="editorial-panel rounded-3xl p-6 lg:col-span-5">
          <div className="flex items-center gap-2.5">
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-terracotta text-xs font-bold text-cream">
              1
            </span>
            <h2 className="font-heading text-xl text-espresso">Upload Your Resume</h2>
          </div>
          <p className="mt-1.5 text-xs text-muted">
            Files are validated, hashed with SHA-256, and stored privately. Never shared publicly.
          </p>

          <div className="mt-5">
            <FileDropzone
              label="Drop your PDF or DOCX resume here"
              hint="Or click to browse · Max 10 MB"
              files={resumeFiles}
              onFilesChange={setResumeFiles}
              onValidationError={setError}
              tone="terracotta"
            />
          </div>

          {isSubmitting && uploadProgress > 0 && uploadProgress < 100 && (
            <div className="mt-4">
              <div className="flex justify-between text-xs text-muted">
                <span>Uploading</span>
                <span>{uploadProgress}%</span>
              </div>
              <div className="mt-1 h-2 overflow-hidden rounded-full bg-beige">
                <div
                  className="h-full rounded-full bg-terracotta transition-all"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}
        </section>

        {/* Step 2: JD Input */}
        <section className="editorial-panel rounded-3xl p-6 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-teal text-xs font-bold text-cream">
                2
              </span>
              <h2 className="font-heading text-xl text-espresso">Target Job Description</h2>
            </div>
            <div className="inline-flex rounded-full border border-border bg-ivory p-1 text-xs font-semibold">
              <button
                type="button"
                onClick={() => setJdMode('paste')}
                className={`cursor-pointer rounded-full px-3.5 py-1.5 transition ${
                  jdMode === 'paste' ? 'bg-teal text-cream' : 'text-muted hover:text-espresso'
                }`}
              >
                Paste JD
              </button>
              <button
                type="button"
                onClick={() => setJdMode('upload')}
                className={`inline-flex cursor-pointer items-center gap-1 rounded-full px-3.5 py-1.5 transition ${
                  jdMode === 'upload' ? 'bg-teal text-cream' : 'text-muted hover:text-espresso'
                }`}
              >
                <FileUp className="h-3.5 w-3.5" />
                Upload File
              </button>
            </div>
          </div>

          <div className="mt-5 space-y-4">
            <EditorialInput
              label="Target Role Title (Optional)"
              placeholder="e.g. Full-Stack Engineer Intern"
              value={jobTitle}
              onChange={(e) => setJobTitle(e.target.value)}
            />

            {jdMode === 'paste' ? (
              <div className="space-y-1.5">
                <label
                  htmlFor="jd-textarea"
                  className="block text-xs font-semibold uppercase tracking-[0.12em] text-espresso/85"
                >
                  Job Description Text
                </label>
                <textarea
                  id="jd-textarea"
                  rows={8}
                  placeholder="Paste the full job description including required skills, preferred qualifications, and responsibilities…"
                  value={jdText}
                  onChange={(e) => setJdText(e.target.value)}
                  className="w-full rounded-2xl border border-border bg-cream px-4 py-3 text-sm leading-relaxed text-espresso placeholder:text-muted/65 focus:border-teal focus:outline-none focus:ring-2 focus:ring-teal/20"
                />
                <p className="text-xs text-muted">
                  Minimum 20 characters. Include “Required” and “Preferred” headings for sharper
                  prioritization.
                </p>
              </div>
            ) : (
              <FileDropzone
                label="Drop the Job Description (PDF or DOCX)"
                hint="Or click to browse · Text-selectable document"
                files={jdFiles}
                onFilesChange={setJdFiles}
                onValidationError={setError}
                tone="teal"
              />
            )}
          </div>
        </section>
      </div>

      {/* Action Footer */}
      <section className="editorial-card flex flex-wrap items-center justify-between gap-4 rounded-3xl p-6">
        <div className="flex items-center gap-3 text-sm text-muted">
          <Sparkles className="h-5 w-5 text-terracotta" />
          <span>
            {stage ?? 'Baseline hybrid NLP & TF-IDF semantic engine — zero fabricated scores or evidence.'}
          </span>
        </div>
        <EditorialButton
          variant="terracotta"
          isLoading={isSubmitting}
          loadingText="Analyzing…"
          onClick={handleAnalyze}
        >
          Analyze Resume
        </EditorialButton>
      </section>
    </div>
  )
}
