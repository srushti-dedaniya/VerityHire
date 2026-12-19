import { ArrowRight, Code2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { phaseDService } from '@/services/assessment/phaseDService'

interface AssignedItem {
  assignment_id: string
  title: string
  job_role: string | null
  difficulty: string
  duration_minutes: number
  status: string
  deadline: string | null
  question_count: number
}

export default function CodingAssessments() {
  const [items, setItems] = useState<AssignedItem[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    phaseDService
      .listStudentAssessments()
      .then(setItems)
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <FullPageLoader message="Loading your assigned assessments…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <p className="font-accent text-2xl text-terracotta">Technical Challenges</p>
        <h1 className="font-display text-3xl font-semibold text-espresso">Coding Assessments</h1>
        <p className="mt-1 text-sm text-muted">
          Review instructions and monitoring consent before starting any assessment.
        </p>
      </div>

      {items.length === 0 ? (
        <div className="editorial-card rounded-3xl p-10 text-center">
          <Code2 className="mx-auto h-8 w-8 text-terracotta/70" />
          <p className="mt-3 text-sm text-muted">No coding assessments assigned yet.</p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {items.map((item) => (
            <div key={item.assignment_id} className="editorial-card rounded-3xl p-6">
              <div className="flex items-center justify-between">
                <span className="rounded-full bg-ivory px-2.5 py-0.5 text-[11px] font-semibold uppercase text-terracotta">
                  {item.difficulty}
                </span>
                <span className="rounded-full bg-teal/10 px-2.5 py-0.5 text-[11px] font-semibold capitalize text-teal">
                  {item.status.replace('_', ' ')}
                </span>
              </div>
              <h2 className="mt-3 font-heading text-xl text-espresso">{item.title}</h2>
              <p className="mt-1 text-xs text-muted">
                {item.question_count} question(s) · {item.duration_minutes} mins
                {item.deadline ? ` · Due ${new Date(item.deadline).toLocaleDateString()}` : ''}
              </p>
              <Link
                to={`/student/coding-assessments/${item.assignment_id}`}
                className="mt-5 inline-flex items-center gap-2 rounded-full bg-terracotta px-5 py-2 text-xs font-semibold text-cream hover:bg-terracotta-dark"
              >
                {item.status === 'submitted' ? 'View Status' : 'Open Assessment'}
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
