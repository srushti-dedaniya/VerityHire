import { AlertCircle, CheckCircle2, Plus, Send, Sparkles } from 'lucide-react'
import { useEffect, useState } from 'react'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseDService } from '@/services/assessment/phaseDService'

interface AssessmentSummary {
  id: string
  title: string
  difficulty: string
  duration_minutes: number
  status: string
  question_count: number
}

interface SuggestedQ {
  title: string
  category: string
  difficulty: string
  description: string
  input_format: string
  output_format: string
  constraints: string
  sample_input: string
  sample_output: string
  explanation: string
  marks: number
  test_cases: Array<{ input: string; expected_output: string; is_hidden: boolean }>
}

export default function AssessmentBuilder() {
  const [list, setList] = useState<AssessmentSummary[]>([])
  const [title, setTitle] = useState('')
  const [jobRole, setJobRole] = useState('Backend Developer')
  const [difficulty, setDifficulty] = useState('medium')
  const [duration, setDuration] = useState(60)
  const [skillsInput, setSkillsInput] = useState('python, sql, data structures')
  const [activeId, setActiveId] = useState<string | null>(null)
  const [suggested, setSuggested] = useState<SuggestedQ[]>([])
  const [assignEmail, setAssignEmail] = useState('')
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const refresh = () => phaseDService.listAssessments().then(setList).catch(() => {})
  useEffect(() => {
    refresh()
  }, [])

  const handleCreate = async () => {
    setError(null)
    if (title.trim().length < 2) {
      setError('Enter an assessment title.')
      return
    }
    setBusy(true)
    try {
      const created = await phaseDService.createAssessment({
        title: title.trim(),
        job_role: jobRole.trim(),
        difficulty,
        duration_minutes: duration,
      })
      setActiveId(created.id)
      setMessage(`Draft assessment "${created.title}" created.`)
      setTitle('')
      refresh()
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not create assessment.'))
    } finally {
      setBusy(false)
    }
  }

  const handleSuggest = async () => {
    setError(null)
    const skills = skillsInput.split(',').map((s) => s.trim()).filter(Boolean)
    const qs = await phaseDService.suggestQuestions({ required_skills: skills, difficulty, count: 3 })
    setSuggested(qs)
  }

  const handleAddSuggested = async (q: SuggestedQ) => {
    if (!activeId) {
      setError('Create or select an assessment first.')
      return
    }
    await phaseDService.addQuestion(activeId, { ...q, is_ai_suggested: true, hr_reviewed: true })
    setMessage(`Added "${q.title}" with encrypted hidden test cases.`)
    refresh()
  }

  const handlePublish = async (id: string) => {
    setError(null)
    try {
      await phaseDService.publishAssessment(id)
      setMessage('Assessment published successfully.')
      refresh()
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Add at least one question before publishing.'))
    }
  }

  const handleAssign = async (id: string) => {
    setError(null)
    if (!assignEmail.trim()) {
      setError('Enter a student email address to assign.')
      return
    }
    try {
      const res = await phaseDService.assignAssessment(id, { student_emails: [assignEmail.trim()] })
      setMessage(`Assigned to ${res.assigned_count} student(s).`)
      setAssignEmail('')
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not assign assessment.'))
    }
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-teal">
          Coding Assessments
        </p>
        <h1 className="mt-1 font-display text-3xl font-semibold text-espresso">
          Assessment Builder
        </h1>
        <p className="mt-1 text-sm text-muted">
          Create drafts, review curated AI-suggested questions with encrypted hidden test cases,
          publish, and assign to students.
        </p>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {message && (
        <div role="status" className="flex items-start gap-2 rounded-2xl border border-teal/30 bg-teal/5 px-4 py-3 text-sm text-teal">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{message}</span>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        <section className="editorial-panel space-y-4 rounded-3xl p-6 lg:col-span-6">
          <h2 className="font-heading text-xl text-espresso">New Draft Assessment</h2>
          <EditorialInput label="Assessment Title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Backend Screening Round 1" />
          <div className="grid gap-3 sm:grid-cols-3">
            <EditorialInput label="Target Role" value={jobRole} onChange={(e) => setJobRole(e.target.value)} />
            <div className="space-y-1.5">
              <label htmlFor="diff-sel" className="block text-xs font-semibold uppercase tracking-[0.12em] text-espresso/85">Difficulty</label>
              <select id="diff-sel" value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="w-full rounded-2xl border border-border bg-cream px-3 py-3 text-sm">
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
            <EditorialInput label="Minutes" type="number" value={duration} onChange={(e) => setDuration(Number(e.target.value) || 60)} />
          </div>
          <EditorialButton variant="teal" isLoading={busy} onClick={handleCreate}>
            <Plus className="h-4 w-4" />
            Create Draft
          </EditorialButton>
        </section>

        <section className="editorial-panel space-y-4 rounded-3xl p-6 lg:col-span-6">
          <h2 className="font-heading text-xl text-espresso">AI Question Assistant</h2>
          <EditorialInput
            label="Required Skills (comma-separated)"
            value={skillsInput}
            onChange={(e) => setSkillsInput(e.target.value)}
          />
          <EditorialButton variant="terracotta" onClick={handleSuggest}>
            <Sparkles className="h-4 w-4" />
            Recommend Questions
          </EditorialButton>

          <div className="space-y-2.5">
            {suggested.map((q) => (
              <div key={q.title} className="rounded-2xl border border-border bg-ivory/75 p-4 text-xs">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-sm font-semibold text-espresso">{q.title}</p>
                    <p className="text-muted">{q.category} · {q.difficulty} · {q.marks} marks</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleAddSuggested(q)}
                    className="cursor-pointer rounded-full bg-teal px-3 py-1 font-semibold text-cream"
                  >
                    + Add
                  </button>
                </div>
                <p className="mt-1.5 text-espresso/85">{q.description}</p>
              </div>
            ))}
          </div>
        </section>
      </div>

      <section className="editorial-card rounded-3xl p-6">
        <h2 className="font-heading text-xl text-espresso">Your Assessments</h2>
        <div className="mt-3 flex items-center gap-3 pb-4">
          <input
            type="email"
            placeholder="Student email to assign…"
            value={assignEmail}
            onChange={(e) => setAssignEmail(e.target.value)}
            className="w-72 rounded-full border border-border bg-ivory/60 px-4 py-2 text-xs"
          />
        </div>
        <div className="divide-y divide-border/70 text-sm">
          {list.map((a) => (
            <div key={a.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
              <div>
                <button
                  type="button"
                  onClick={() => setActiveId(a.id)}
                  className={`cursor-pointer text-left font-semibold ${activeId === a.id ? 'text-terracotta underline' : 'text-espresso'}`}
                >
                  {a.title}
                </button>
                <p className="text-xs text-muted">
                  {a.question_count} question(s) · {a.duration_minutes}m · {a.status}
                </p>
              </div>
              <div className="flex items-center gap-2">
                {a.status === 'draft' && (
                  <button
                    type="button"
                    onClick={() => handlePublish(a.id)}
                    className="cursor-pointer rounded-full border border-teal px-3.5 py-1.5 text-xs font-semibold text-teal"
                  >
                    Publish
                  </button>
                )}
                {a.status === 'published' && (
                  <button
                    type="button"
                    onClick={() => handleAssign(a.id)}
                    className="inline-flex cursor-pointer items-center gap-1 rounded-full bg-teal px-3.5 py-1.5 text-xs font-semibold text-cream"
                  >
                    <Send className="h-3 w-3" />
                    Assign
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
