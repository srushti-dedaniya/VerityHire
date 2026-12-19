import { ArrowLeft, CheckCircle2, Circle, ExternalLink, RefreshCw } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import FullPageLoader from '@/components/common/FullPageLoader'
import { phaseCService } from '@/services/student/phaseCService'
import type { LearningRoadmapRecord, RoadmapTaskItem } from '@/types/phaseC'

export default function RoadmapDetails() {
  const { roadmapId = '' } = useParams<{ roadmapId: string }>()
  const [roadmap, setRoadmap] = useState<LearningRoadmapRecord | null>(null)
  const [loading, setLoading] = useState(true)
  const [regenerating, setRegenerating] = useState(false)

  useEffect(() => {
    phaseCService
      .getRoadmap(roadmapId)
      .then(setRoadmap)
      .finally(() => setLoading(false))
  }, [roadmapId])

  const handleToggle = async (task: RoadmapTaskItem) => {
    if (!roadmap) return
    const nextStatus = task.status === 'completed' ? 'pending' : 'completed'
    const updated = await phaseCService.updateTask(roadmap.id, task.id, { status: nextStatus })
    setRoadmap(updated)
  }

  const handleRegenerate = async () => {
    if (!roadmap) return
    setRegenerating(true)
    try {
      const updated = await phaseCService.regenerateRoadmap(roadmap.id)
      setRoadmap(updated)
    } finally {
      setRegenerating(false)
    }
  }

  if (loading || !roadmap) return <FullPageLoader message="Loading roadmap milestones…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link to="/student/roadmap" className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.14em] text-muted hover:text-espresso">
            <ArrowLeft className="h-3.5 w-3.5" />
            All Roadmaps
          </Link>
          <h1 className="mt-2 font-display text-3xl font-semibold text-espresso">{roadmap.title}</h1>
          <p className="mt-1 text-sm text-muted">
            Completing tasks tracks study progress; proficiency updates only from evidence or formal
            assessments.
          </p>
        </div>
        <button
          type="button"
          disabled={regenerating}
          onClick={handleRegenerate}
          className="inline-flex cursor-pointer items-center gap-2 rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${regenerating ? 'animate-spin' : ''}`} />
          Update with Latest Gaps
        </button>
      </div>

      <section className="editorial-panel rounded-3xl p-6">
        <div className="flex items-center justify-between text-sm">
          <span className="font-semibold text-espresso">Overall Completion</span>
          <span className="font-display text-2xl font-semibold text-teal">
            {roadmap.progress.overall_percent.toFixed(0)}%
          </span>
        </div>
        <div className="mt-2.5 h-3 overflow-hidden rounded-full bg-beige">
          <div
            className="h-full rounded-full bg-teal transition-all"
            style={{ width: `${roadmap.progress.overall_percent}%` }}
          />
        </div>
      </section>

      <div className="space-y-5">
        {roadmap.weeks?.map((week) => (
          <section key={week.id} className="editorial-card rounded-3xl p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-heading text-2xl text-espresso">{week.title}</h2>
              <span className="rounded-full bg-ivory px-3 py-1 text-xs font-semibold capitalize text-espresso">
                {week.completion_status.replace('_', ' ')}
              </span>
            </div>
            {week.description && <p className="mt-1 text-xs text-muted">{week.description}</p>}

            <div className="mt-4 space-y-3">
              {week.tasks.map((task) => (
                <div
                  key={task.id}
                  className={`rounded-2xl border p-4 transition ${
                    task.status === 'completed' ? 'border-teal/40 bg-teal/5' : 'border-border bg-cream'
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <button
                      type="button"
                      onClick={() => handleToggle(task)}
                      className="flex cursor-pointer items-start gap-3 text-left"
                    >
                      {task.status === 'completed' ? (
                        <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-teal" />
                      ) : (
                        <Circle className="mt-0.5 h-5 w-5 shrink-0 text-muted" />
                      )}
                      <div>
                        <p className={`text-sm font-semibold ${task.status === 'completed' ? 'text-teal line-through' : 'text-espresso'}`}>
                          {task.title}
                        </p>
                        <p className="mt-0.5 text-xs text-muted">{task.description}</p>
                        <div className="mt-2 flex flex-wrap gap-2">
                          <span className="rounded-full bg-beige/70 px-2 py-0.5 text-[10px] font-semibold text-espresso">
                            {task.skill_name}
                          </span>
                          <span className="rounded-full bg-ivory px-2 py-0.5 text-[10px] text-muted">
                            ~{task.estimated_duration_minutes} min
                          </span>
                          {task.resource_links?.map((res, idx) =>
                            res.url ? (
                              <a
                                key={idx}
                                href={res.url}
                                target="_blank"
                                rel="noreferrer"
                                onClick={(e) => e.stopPropagation()}
                                className="inline-flex items-center gap-1 rounded-full bg-teal/10 px-2 py-0.5 text-[10px] font-semibold text-teal hover:underline"
                              >
                                {res.title} <ExternalLink className="h-2.5 w-2.5" />
                              </a>
                            ) : null,
                          )}
                        </div>
                      </div>
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </section>
        ))}
      </div>
    </div>
  )
}
