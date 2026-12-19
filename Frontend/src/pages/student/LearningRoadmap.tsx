import { AlertCircle, ArrowRight, BookOpen, Plus } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseCService } from '@/services/student/phaseCService'
import type { LearningRoadmapRecord } from '@/types/phaseC'

export default function LearningRoadmap() {
  const navigate = useNavigate()
  const [roadmaps, setRoadmaps] = useState<LearningRoadmapRecord[]>([])
  const [targetRole, setTargetRole] = useState('Full-Stack Developer')
  const [weeks, setWeeks] = useState(4)
  const [dailyMinutes, setDailyMinutes] = useState(60)
  const [loading, setLoading] = useState(true)
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    phaseCService
      .listRoadmaps()
      .then(setRoadmaps)
      .finally(() => setLoading(false))
  }, [])

  const handleGenerate = async () => {
    setError(null)
    if (targetRole.trim().length < 2) {
      setError('Enter a target role for your roadmap.')
      return
    }
    setCreating(true)
    try {
      const created = await phaseCService.generateRoadmap({
        target_role: targetRole.trim(),
        duration_weeks: weeks,
        daily_learning_minutes: dailyMinutes,
      })
      navigate(`/student/roadmaps/${created.id}`)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not generate roadmap.'))
    } finally {
      setCreating(false)
    }
  }

  if (loading) return <FullPageLoader message="Loading your learning roadmaps…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <p className="font-accent text-2xl text-terracotta">Guided Growth</p>
        <h1 className="font-display text-3xl font-semibold text-espresso">
          Personalized Learning Roadmaps
        </h1>
        <p className="mt-1 max-w-2xl text-sm text-muted">
          Adaptive weekly milestones generated from your actual skill gaps and daily schedule.
          Roadmaps remain private to your account.
        </p>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <section className="editorial-panel grid gap-4 rounded-3xl p-6 sm:grid-cols-4 sm:items-end">
        <div className="sm:col-span-2">
          <EditorialInput label="Target Role" value={targetRole} onChange={(e) => setTargetRole(e.target.value)} />
        </div>
        <EditorialInput
          label="Weeks"
          type="number"
          min={1}
          max={16}
          value={weeks}
          onChange={(e) => setWeeks(Number(e.target.value) || 4)}
        />
        <EditorialInput
          label="Min / Day"
          type="number"
          min={15}
          max={360}
          value={dailyMinutes}
          onChange={(e) => setDailyMinutes(Number(e.target.value) || 60)}
        />
        <div className="sm:col-span-4 flex justify-end">
          <EditorialButton variant="teal" isLoading={creating} loadingText="Generating…" onClick={handleGenerate}>
            <Plus className="h-4 w-4" />
            Generate Roadmap
          </EditorialButton>
        </div>
      </section>

      <div className="grid gap-4 md:grid-cols-2">
        {roadmaps.map((rm) => (
          <div key={rm.id} className="editorial-card rounded-3xl p-6">
            <div className="flex items-start justify-between">
              <div>
                <h2 className="font-heading text-xl text-espresso">{rm.title}</h2>
                <p className="mt-1 text-xs text-muted">
                  {rm.duration_weeks} weeks · {rm.daily_learning_minutes} min/day
                </p>
              </div>
              <span className="rounded-full bg-teal/10 px-2.5 py-0.5 text-xs font-semibold text-teal">
                {rm.progress.overall_percent.toFixed(0)}%
              </span>
            </div>
            <div className="mt-3 h-2 overflow-hidden rounded-full bg-beige">
              <div
                className="h-full rounded-full bg-teal transition-all"
                style={{ width: `${rm.progress.overall_percent}%` }}
              />
            </div>
            <div className="mt-4 flex items-center justify-between text-xs text-muted">
              <span>{rm.progress.completed_tasks} / {rm.progress.total_tasks} tasks complete</span>
              <Link to={`/student/roadmaps/${rm.id}`} className="inline-flex items-center gap-1 font-semibold text-terracotta hover:underline">
                Open Plan <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        ))}
        {roadmaps.length === 0 && (
          <div className="editorial-card rounded-3xl p-10 text-center md:col-span-2">
            <BookOpen className="mx-auto h-7 w-7 text-teal/70" />
            <p className="mt-2 text-sm text-muted">No roadmaps yet. Generate your first plan above!</p>
          </div>
        )}
      </div>
    </div>
  )
}
