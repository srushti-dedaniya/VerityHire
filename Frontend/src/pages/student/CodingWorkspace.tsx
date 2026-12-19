import Editor from '@monaco-editor/react'
import { AlertCircle, Clock, Play, Send, ShieldAlert } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import EditorialButton from '@/components/ui/EditorialButton'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseDService } from '@/services/assessment/phaseDService'

interface QuestionDTO {
  id: string
  title: string
  description: string
  input_format: string | null
  output_format: string | null
  constraints: string | null
  sample_input: string | null
  sample_output: string | null
  difficulty: string
  marks: number
}

export default function CodingWorkspace() {
  const { assignmentId = '' } = useParams<{ assignmentId: string }>()
  const [detail, setDetail] = useState<{
    assignment_id: string
    status: string
    session_id: string | null
    assessment: { title: string; duration_minutes: number; allowed_languages: string[]; questions: QuestionDTO[] }
  } | null>(null)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [activeQIdx, setActiveQIdx] = useState(0)
  const [language, setLanguage] = useState('python')
  const [code, setCode] = useState('# Write your solution here\n')
  const [consentChecked, setConsentChecked] = useState(false)
  const [output, setOutput] = useState<string | null>(null)
  const [focusWarnings, setFocusWarnings] = useState(0)
  const [secondsLeft, setSecondsLeft] = useState(0)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    phaseDService
      .getStudentAssessment(assignmentId)
      .then((d) => {
        setDetail(d)
        setSessionId(d.session_id)
        setSecondsLeft(d.assessment.duration_minutes * 60)
        if (d.assessment.allowed_languages?.length) {
          setLanguage(d.assessment.allowed_languages[0])
        }
      })
      .catch((err) => setError(extractApiErrorMessage(err, 'Could not load assessment.')))
      .finally(() => setLoading(false))
  }, [assignmentId])

  // Countdown timer when session active
  useEffect(() => {
    if (!sessionId || secondsLeft <= 0) return
    const timer = window.setInterval(() => setSecondsLeft((s) => Math.max(0, s - 1)), 1000)
    return () => window.clearInterval(timer)
  }, [sessionId, secondsLeft])

  // Consent-based browser visibility / focus event monitoring (informational only)
  useEffect(() => {
    if (!sessionId) return
    const onVis = () => {
      if (document.hidden) {
        setFocusWarnings((c) => c + 1)
        phaseDService.logIntegrityEvent(assignmentId, 'tab_hidden').catch(() => {})
      }
    }
    const onBlur = () => {
      setFocusWarnings((c) => c + 1)
      phaseDService.logIntegrityEvent(assignmentId, 'window_blur').catch(() => {})
    }
    document.addEventListener('visibilitychange', onVis)
    window.addEventListener('blur', onBlur)
    return () => {
      document.removeEventListener('visibilitychange', onVis)
      window.removeEventListener('blur', onBlur)
    }
  }, [sessionId, assignmentId])

  const handleStart = async () => {
    setError(null)
    try {
      const res = await phaseDService.startAssessment(assignmentId, {
        monitoring_consent: consentChecked,
        camera_consent: false,
        microphone_consent: false,
      })
      setSessionId(res.session_id)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not start assessment.'))
    }
  }

  const handleRun = async () => {
    setBusy(true)
    setOutput(null)
    setError(null)
    try {
      const q = detail?.assessment.questions[activeQIdx]
      const res = await phaseDService.runCode({ language, source_code: code, stdin: q?.sample_input ?? '' })
      setOutput(`Status: ${res.status}\nOutput:\n${res.stdout || res.stderr || res.compile_output || '(empty)'}`)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Execution provider unavailable. Set JUDGE0_API_URL in Backend/.env.'))
    } finally {
      setBusy(false)
    }
  }

  const handleSubmitCode = async () => {
    if (!sessionId || !detail) return
    const q = detail.assessment.questions[activeQIdx]
    setBusy(true)
    setError(null)
    try {
      const res = await phaseDService.submitCode({
        session_id: sessionId,
        question_id: q.id,
        language,
        source_code: code,
      })
      setOutput(
        `Submission Status: ${res.execution_status}\nPassed: ${res.passed_count} / ${res.total_count}\nMarks: ${res.marks_obtained}\n${res.message ?? ''}`,
      )
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Submission failed.'))
    } finally {
      setBusy(false)
    }
  }

  const handleFinish = async () => {
    await phaseDService.submitAssessment(assignmentId)
    setDetail((prev) => (prev ? { ...prev, status: 'submitted' } : prev))
    setOutput('Assessment finalized and submitted successfully.')
  }

  if (loading) return <FullPageLoader message="Preparing coding environment…" />
  if (!detail) return <p className="text-sm text-danger">{error ?? 'Assessment not found.'}</p>

  const activeQ = detail.assessment.questions[activeQIdx]
  const mins = Math.floor(secondsLeft / 60)
  const secs = String(secondsLeft % 60).padStart(2, '0')

  if (!sessionId) {
    return (
      <div className="editorial-panel mx-auto max-w-2xl rounded-3xl p-8">
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-terracotta">
          Instructions &amp; Consent
        </p>
        <h1 className="mt-2 font-display text-3xl font-semibold text-espresso">
          {detail.assessment.title}
        </h1>
        <p className="mt-2 text-sm text-muted">
          Duration: {detail.assessment.duration_minutes} min · Questions: {detail.assessment.questions.length}
        </p>
        <div className="mt-5 rounded-2xl bg-ivory p-4 text-xs leading-relaxed text-espresso">
          <p className="font-semibold">Monitoring Notice</p>
          <p className="mt-1 text-muted">
            When started with consent, browser tab-hide and window-blur events are logged for HR
            transparency. Focus-loss events do not automatically indicate cheating. No camera or
            microphone is activated without explicit permission.
          </p>
        </div>
        <label className="mt-5 flex cursor-pointer items-center gap-2.5 text-sm text-espresso">
          <input
            type="checkbox"
            checked={consentChecked}
            onChange={(e) => setConsentChecked(e.target.checked)}
            className="h-4 w-4 accent-teal"
          />
          I have read the instructions and consent to session event logging.
        </label>
        <div className="mt-6">
          <EditorialButton variant="terracotta" disabled={!consentChecked} onClick={handleStart}>
            Begin Assessment
          </EditorialButton>
        </div>
      </div>
    )
  }

  return (
    <div className="animate-fade-in space-y-4">
      <div className="editorial-card flex flex-wrap items-center justify-between gap-3 rounded-2xl px-5 py-3">
        <div>
          <h1 className="font-heading text-xl text-espresso">{detail.assessment.title}</h1>
          {focusWarnings > 0 && (
            <p className="flex items-center gap-1 text-xs text-warning">
              <ShieldAlert className="h-3.5 w-3.5" />
              Focus-loss events logged: {focusWarnings}
            </p>
          )}
        </div>
        <div className="flex items-center gap-3">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-ivory px-3 py-1 text-sm font-semibold text-espresso">
            <Clock className="h-4 w-4 text-terracotta" />
            {mins}:{secs}
          </span>
          <button
            type="button"
            onClick={handleFinish}
            className="cursor-pointer rounded-full bg-teal px-4 py-1.5 text-xs font-semibold text-cream"
          >
            Finish Assessment
          </button>
        </div>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-12">
        <section className="editorial-card rounded-3xl p-5 lg:col-span-5">
          <div className="mb-3 flex flex-wrap gap-2">
            {detail.assessment.questions.map((q, idx) => (
              <button
                key={q.id}
                type="button"
                onClick={() => setActiveQIdx(idx)}
                className={`cursor-pointer rounded-full px-3 py-1 text-xs font-semibold ${
                  idx === activeQIdx ? 'bg-terracotta text-cream' : 'bg-ivory text-espresso'
                }`}
              >
                Q{idx + 1}
              </button>
            ))}
          </div>
          {activeQ && (
            <div className="space-y-3 text-sm">
              <h2 className="font-heading text-2xl text-espresso">{activeQ.title}</h2>
              <p className="text-xs uppercase text-muted">
                {activeQ.difficulty} · {activeQ.marks} marks
              </p>
              <p className="leading-relaxed text-espresso">{activeQ.description}</p>
              {activeQ.constraints && (
                <div className="rounded-xl bg-ivory p-3 text-xs">
                  <strong>Constraints:</strong> {activeQ.constraints}
                </div>
              )}
              {activeQ.sample_input !== null && (
                <div className="rounded-xl bg-ivory p-3 font-mono text-xs">
                  <p className="font-sans font-semibold text-espresso">Sample Input</p>
                  <pre className="mt-1 whitespace-pre-wrap">{activeQ.sample_input}</pre>
                  <p className="mt-2 font-sans font-semibold text-espresso">Sample Output</p>
                  <pre className="mt-1 whitespace-pre-wrap">{activeQ.sample_output}</pre>
                </div>
              )}
            </div>
          )}
        </section>

        <section className="flex flex-col gap-3 lg:col-span-7">
          <div className="editorial-card overflow-hidden rounded-3xl">
            <div className="flex items-center justify-between border-b border-border bg-ivory px-4 py-2.5">
              <select
                aria-label="Select programming language"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="rounded-full border border-border bg-cream px-3 py-1 text-xs font-semibold text-espresso"
              >
                {(detail.assessment.allowed_languages ?? ['python', 'javascript', 'java', 'cpp']).map((l) => (
                  <option key={l} value={l}>
                    {l.toUpperCase()}
                  </option>
                ))}
              </select>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={busy}
                  onClick={handleRun}
                  className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-border bg-cream px-3.5 py-1.5 text-xs font-semibold text-espresso"
                >
                  <Play className="h-3.5 w-3.5" />
                  Run
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={handleSubmitCode}
                  className="inline-flex cursor-pointer items-center gap-1 rounded-full bg-teal px-3.5 py-1.5 text-xs font-semibold text-cream"
                >
                  <Send className="h-3.5 w-3.5" />
                  Submit
                </button>
              </div>
            </div>
            <div className="h-80">
              <Editor
                height="100%"
                language={language === 'cpp' ? 'cpp' : language}
                value={code}
                onChange={(v) => setCode(v ?? '')}
                theme="light"
                options={{ minimap: { enabled: false }, fontSize: 14 }}
              />
            </div>
          </div>

          <div className="editorial-card rounded-2xl p-4">
            <p className="text-xs font-semibold uppercase tracking-wider text-muted">
              Execution Output
            </p>
            <pre className="mt-2 min-h-[4rem] whitespace-pre-wrap rounded-xl bg-ivory p-3 font-mono text-xs text-espresso">
              {output ?? 'Click Run (sample input) or Submit (public + hidden test cases).'}
            </pre>
          </div>
        </section>
      </div>
    </div>
  )
}
