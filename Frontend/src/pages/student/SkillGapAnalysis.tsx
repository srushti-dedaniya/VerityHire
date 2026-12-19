import { AlertCircle, ArrowRight, Sparkles } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import FullPageLoader from '@/components/common/FullPageLoader'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseCService } from '@/services/student/phaseCService'
import type { SkillGapAnalysisRecord } from '@/types/phaseC'

const CATEGORY_BADGE: Record<string, string> = {
  'Strong Skills': 'bg-teal text-cream',
  'Demonstrated Skills': 'bg-teal/15 text-teal',
  'Mentioned but Not Demonstrated': 'bg-beige text-espresso',
  'Partially Matched Skills': 'bg-warning/15 text-warning',
  'Missing Mandatory Skills': 'bg-danger/15 text-danger',
  'Missing Preferred Skills': 'bg-ivory border border-border text-muted',
}

export default function SkillGapAnalysis() {
  const [targetRole, setTargetRole] = useState('Full-Stack Developer')
  const [jdText, setJdText] = useState('')
  const [gap, setGap] = useState<SkillGapAnalysisRecord | null>(null)
  const [disclaimer, setDisclaimer] = useState('')
  const [loading, setLoading] = useState(true)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    phaseCService
      .getMySkills()
      .then((res) => {
        if (res.latest_gap_analysis) setGap(res.latest_gap_analysis)
        setDisclaimer(res.disclaimer)
      })
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  const handleAnalyze = async () => {
    setError(null)
    if (targetRole.trim().length < 2) {
      setError('Enter a target job role.')
      return
    }
    setRunning(true)
    try {
      const result = await phaseCService.analyzeGaps({
        target_role: targetRole.trim(),
        job_description_text: jdText.trim().length >= 20 ? jdText.trim() : undefined,
      })
      setGap(result)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Run a resume analysis or paste a JD to compute skill gaps.'))
    } finally {
      setRunning(false)
    }
  }

  if (loading) return <FullPageLoader message="Loading skill intelligence…" />

  const chartData = gap
    ? [
        { name: 'Strong', count: gap.summary_stats.strong_count },
        { name: 'Demonstrated', count: gap.summary_stats.demonstrated_count },
        { name: 'Mentioned', count: gap.summary_stats.mentioned_only_count },
        { name: 'Partial', count: gap.summary_stats.partial_count },
        { name: 'Miss Mand.', count: gap.summary_stats.missing_mandatory_count },
        { name: 'Miss Pref.', count: gap.summary_stats.missing_preferred_count },
      ]
    : []

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-accent text-2xl text-terracotta">Skill Intelligence</p>
          <h1 className="font-display text-3xl font-semibold text-espresso sm:text-4xl">
            Skill Gap Analysis
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-muted">
            Compare your resume, GitHub, project, and certificate evidence against target role
            requirements. {disclaimer}
          </p>
        </div>
        <Link
          to="/student/roadmap"
          className="inline-flex items-center gap-2 rounded-full bg-teal px-5 py-2.5 text-sm font-semibold text-cream hover:bg-teal-dark"
        >
          <Sparkles className="h-4 w-4" />
          Build Learning Roadmap
        </Link>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <section className="editorial-panel grid gap-4 rounded-3xl p-6 lg:grid-cols-12">
        <div className="space-y-3 lg:col-span-4">
          <EditorialInput
            label="Target Job Role"
            value={targetRole}
            onChange={(e) => setTargetRole(e.target.value)}
            placeholder="e.g. Backend Engineer"
          />
          <EditorialButton
            variant="terracotta"
            fullWidth
            isLoading={running}
            loadingText="Analyzing…"
            onClick={handleAnalyze}
          >
            Analyze Skill Gaps
          </EditorialButton>
        </div>
        <div className="lg:col-span-8">
          <label htmlFor="gap-jd" className="block text-xs font-semibold uppercase tracking-[0.12em] text-espresso/85">
            Target Job Description (optional if using latest analysis)
          </label>
          <textarea
            id="gap-jd"
            rows={4}
            value={jdText}
            onChange={(e) => setJdText(e.target.value)}
            placeholder="Paste a target JD to evaluate specific mandatory and preferred skills…"
            className="mt-1.5 w-full rounded-2xl border border-border bg-cream px-4 py-2.5 text-sm text-espresso focus:border-teal focus:outline-none"
          />
        </div>
      </section>

      {gap && (
        <>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { label: 'Required Skills', value: gap.summary_stats.total_required },
              { label: 'Demonstrated', value: gap.summary_stats.strong_count + gap.summary_stats.demonstrated_count },
              { label: 'Missing Mandatory', value: gap.summary_stats.missing_mandatory_count },
              { label: 'External Evidence', value: gap.summary_stats.external_evidence_count },
            ].map((s) => (
              <div key={s.label} className="editorial-card rounded-2xl border-l-4 border-l-terracotta p-5">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-muted">{s.label}</p>
                <p className="mt-2 font-display text-3xl font-semibold text-espresso">{s.value}</p>
              </div>
            ))}
          </section>

          <section className="editorial-card rounded-3xl p-6">
            <h2 className="font-heading text-xl text-espresso">Skill Coverage Distribution</h2>
            <div className="mt-4 h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5D5C1" />
                  <XAxis dataKey="name" tick={{ fill: '#29251F', fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fill: '#655B4E', fontSize: 11 }} />
                  <Tooltip contentStyle={{ backgroundColor: '#FFFCF8', borderColor: '#D8C7B2', borderRadius: '14px' }} />
                  <Bar dataKey="count" fill="#A95635" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>

          <section className="editorial-card overflow-hidden rounded-3xl">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-teal text-xs uppercase tracking-wider text-cream">
                  <tr>
                    <th className="px-5 py-3">Skill</th>
                    <th className="px-5 py-3">Priority</th>
                    <th className="px-5 py-3">Category</th>
                    <th className="px-5 py-3">Est. Proficiency</th>
                    <th className="px-5 py-3">Next Action</th>
                    <th className="px-5 py-3 text-right">Inspect</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/70">
                  {gap.required_skills.map((item) => (
                    <tr key={item.skill_name} className="hover:bg-ivory/45">
                      <td className="px-5 py-3 font-semibold text-espresso">{item.skill_name}</td>
                      <td className="px-5 py-3 text-xs uppercase text-muted">{item.requirement_type}</td>
                      <td className="px-5 py-3">
                        <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${CATEGORY_BADGE[item.category] ?? 'bg-beige text-espresso'}`}>
                          {item.category}
                        </span>
                      </td>
                      <td className="px-5 py-3 text-xs text-espresso">{item.proficiency.level}</td>
                      <td className="max-w-xs px-5 py-3 text-xs text-muted">{item.next_action}</td>
                      <td className="px-5 py-3 text-right">
                        <Link
                          to={`/student/skills/${encodeURIComponent(item.skill_name)}`}
                          className="inline-flex items-center gap-1 font-semibold text-teal hover:underline"
                        >
                          Details
                          <ArrowRight className="h-3.5 w-3.5" />
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  )
}
