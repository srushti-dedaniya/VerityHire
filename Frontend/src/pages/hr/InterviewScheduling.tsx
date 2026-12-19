import { AlertCircle, CalendarClock, Sparkles, Video } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseDService } from '@/services/assessment/phaseDService'

interface InterviewRow {
  id: string
  candidate_name: string
  candidate_email: string
  interview_type: string
  scheduled_at: string
  duration_minutes: number
  status: string
}

export default function InterviewScheduling() {
  const [interviews, setInterviews] = useState<InterviewRow[]>([])
  const [candidateEmail, setCandidateEmail] = useState('')
  const [interviewType, setInterviewType] = useState('Technical Interview')
  const [scheduledAt, setScheduledAt] = useState('')
  const [duration, setDuration] = useState(45)
  const [transcriptText, setTranscriptText] = useState('')
  const [activeIvId, setActiveIvId] = useState<string | null>(null)
  const [analysisOutput, setAnalysisOutput] = useState<Array<{ question_text: string; technical_score: number | null; explanation: string; evidence_excerpt: string | null }> | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)

  const refresh = () => phaseDService.listInterviews().then(setInterviews).catch(() => {})
  useEffect(() => {
    refresh()
  }, [])

  const handleSchedule = async () => {
    setError(null)
    setMessage(null)
    if (!candidateEmail.trim() || !scheduledAt) {
      setError('Enter the candidate email and select a date/time.')
      return
    }
    try {
      await phaseDService.scheduleInterview({
        candidate_email: candidateEmail.trim(),
        interview_type: interviewType,
        scheduled_at: new Date(scheduledAt).toISOString(),
        duration_minutes: duration,
        questions: [
          {
            question_text: 'Explain the difference between a stack and a queue.',
            expected_concepts: ['LIFO', 'FIFO', 'push', 'pop'],
          },
        ],
      })
      setMessage('Interview scheduled successfully.')
      setCandidateEmail('')
      refresh()
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not schedule interview (check for time conflicts).'))
    }
  }

  const handleAnalyzeTranscript = async () => {
    if (!activeIvId || !transcriptText.trim()) return
    setError(null)
    try {
      await phaseDService.saveTranscript(activeIvId, transcriptText.trim())
      const res = await phaseDService.analyzeInterview(activeIvId)
      setAnalysisOutput(res.evaluations)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Interview evaluation failed.'))
    }
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-teal">
          Interview Management
        </p>
        <h1 className="mt-1 font-display text-3xl font-semibold text-espresso">
          Scheduling &amp; AI Evaluation
        </h1>
        <p className="mt-1 text-sm text-muted">
          Conflict-checked scheduling in UTC with local display, WebRTC video rooms, and
          content-only transcript rubric scoring.
        </p>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {message && <p className="rounded-2xl bg-teal/10 px-4 py-2.5 text-sm text-teal">{message}</p>}

      <section className="editorial-panel grid gap-4 rounded-3xl p-6 sm:grid-cols-2 lg:grid-cols-4 lg:items-end">
        <EditorialInput label="Candidate Email" type="email" value={candidateEmail} onChange={(e) => setCandidateEmail(e.target.value)} placeholder="student@university.edu" />
        <div className="space-y-1.5">
          <label htmlFor="iv-type" className="block text-xs font-semibold uppercase tracking-[0.12em] text-espresso/85">Type</label>
          <select id="iv-type" value={interviewType} onChange={(e) => setInterviewType(e.target.value)} className="w-full rounded-2xl border border-border bg-cream px-3 py-3 text-sm">
            <option>Technical Interview</option>
            <option>HR Interview</option>
            <option>Coding Interview</option>
            <option>Project Discussion</option>
            <option>System Design Interview</option>
            <option>Final Interview</option>
          </select>
        </div>
        <EditorialInput label="Date & Time" type="datetime-local" value={scheduledAt} onChange={(e) => setScheduledAt(e.target.value)} />
        <EditorialInput label="Duration (min)" type="number" value={duration} onChange={(e) => setDuration(Number(e.target.value) || 45)} />
        <div className="sm:col-span-2 lg:col-span-4 flex justify-end">
          <EditorialButton variant="teal" onClick={handleSchedule}>
            <CalendarClock className="h-4 w-4" />
            Schedule Interview
          </EditorialButton>
        </div>
      </section>

      <div className="space-y-3">
        {interviews.map((iv) => (
          <div key={iv.id} className="editorial-card flex flex-wrap items-center justify-between gap-3 rounded-3xl p-5">
            <div>
              <h2 className="font-heading text-xl text-espresso">{iv.candidate_name} — {iv.interview_type}</h2>
              <p className="text-xs text-muted">
                {new Date(iv.scheduled_at).toLocaleString()} · {iv.duration_minutes} min · {iv.status}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setActiveIvId(iv.id)}
                className="cursor-pointer rounded-full border border-border bg-cream px-3.5 py-1.5 text-xs font-semibold text-espresso"
              >
                Analyze Transcript
              </button>
              <Link
                to={`/hr/interviews/${iv.id}/room`}
                className="inline-flex items-center gap-1.5 rounded-full bg-teal px-4 py-1.5 text-xs font-semibold text-cream"
              >
                <Video className="h-3.5 w-3.5" />
                Join Room
              </Link>
            </div>
          </div>
        ))}
      </div>

      {activeIvId && (
        <section className="editorial-panel space-y-3 rounded-3xl p-6">
          <h2 className="font-heading text-xl text-espresso">Content-Only Transcript Evaluation</h2>
          <p className="text-xs text-muted">
            No emotion, accent, or facial analysis is performed. Evaluations cite exact transcript
            excerpts or report “Insufficient evidence to evaluate.”
          </p>
          <textarea
            rows={4}
            value={transcriptText}
            onChange={(e) => setTranscriptText(e.target.value)}
            placeholder="Paste reviewed interview transcript…"
            className="w-full rounded-2xl border border-border bg-cream px-4 py-3 text-sm"
          />
          <EditorialButton variant="terracotta" onClick={handleAnalyzeTranscript}>
            <Sparkles className="h-4 w-4" />
            Evaluate Content
          </EditorialButton>
          {analysisOutput && (
            <div className="space-y-2 pt-2">
              {analysisOutput.map((ev, i) => (
                <div key={i} className="rounded-2xl bg-ivory p-4 text-xs">
                  <p className="font-semibold text-espresso">
                    {ev.question_text} — Score: {ev.technical_score !== null ? `${ev.technical_score}%` : 'Insufficient evidence'}
                  </p>
                  <p className="mt-1 text-muted">{ev.explanation}</p>
                  {ev.evidence_excerpt && <p className="mt-1 italic text-espresso">“{ev.evidence_excerpt}”</p>}
                </div>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  )
}
