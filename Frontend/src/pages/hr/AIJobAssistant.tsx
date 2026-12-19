import {
  AlertCircle,
  Check,
  CheckCircle2,
  ClipboardCopy,
  ExternalLink,
  Globe2,
  RefreshCw,
  Send,
  Sparkles,
  Wand2,
} from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseEService } from '@/services/phaseEService'
import {
  type ExternalPostingItem,
  type PlatformRecommendation,
  phaseGService,
} from '@/services/phaseGService'

interface SkillItem {
  skill: string
  reason: string
}

interface ScreeningQuestion {
  category: string
  question: string
  hr_approved: boolean
}

const EXAMPLE_PROMPT =
  'I want a Frontend Developer intern who knows React, JavaScript, HTML, CSS and Tailwind CSS. They should build responsive web pages, integrate APIs, work with backend developers, fix UI bugs and maintain existing frontend components. The internship will be for 3 months.'

export default function AIJobAssistant() {
  const [prompt, setPrompt] = useState('')
  const [generating, setGenerating] = useState(false)
  const [saving, setSaving] = useState(false)
  const [publishing, setPublishing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const [structuredJD, setStructuredJD] = useState<Record<string, any> | null>(null)
  const [plainText, setPlainText] = useState('')
  const [skillAnalysis, setSkillAnalysis] = useState<{
    mandatory: SkillItem[]
    preferred: SkillItem[]
    bonus: SkillItem[]
  }>({ mandatory: [], preferred: [], bonus: [] })
  const [missingFields, setMissingFields] = useState<string[]>([])
  const [followUps, setFollowUps] = useState<string[]>([])
  const [altTitles, setAltTitles] = useState<string[]>([])
  const [questions, setQuestions] = useState<ScreeningQuestion[]>([])
  const [honestyNote, setHonestyNote] = useState('')

  const [location, setLocation] = useState('')
  const [workMode, setWorkMode] = useState('hybrid')
  const [openingsCount, setOpeningsCount] = useState(1)
  const [deadline, setDeadline] = useState('')

  const [savedJobId, setSavedJobId] = useState<string | null>(null)
  const [recommendations, setRecommendations] = useState<PlatformRecommendation[]>([])
  const [selectedPlatforms, setSelectedPlatforms] = useState<string[]>(['verityhire', 'linkedin', 'internshala'])
  const [confirmedByHR, setConfirmedByHR] = useState(false)
  const [postings, setPostings] = useState<ExternalPostingItem[]>([])
  const [manualUrls, setManualUrls] = useState<Record<string, string>>({})
  const [copiedKey, setCopiedKey] = useState<string | null>(null)

  const copyText = async (key: string, value: string) => {
    try {
      await navigator.clipboard.writeText(value)
      setCopiedKey(key)
      setTimeout(() => setCopiedKey(null), 1800)
    } catch {
      setError('Clipboard permission blocked. Select and copy the text manually.')
    }
  }

  const handleGenerate = async () => {
    setError(null)
    setNotice(null)
    if (prompt.trim().length < 15) {
      setError('Describe the role in at least 15 characters so AI can build a meaningful draft.')
      return
    }
    setGenerating(true)
    try {
      const res = await phaseGService.generateJD({
        prompt_text: prompt.trim(),
        overrides: {
          location: location.trim() || undefined,
          work_mode: workMode || undefined,
          openings_count: openingsCount || 1,
          application_deadline: deadline || undefined,
        },
      })
      setStructuredJD(res.structured_jd)
      setPlainText(res.plain_text_description)
      setSkillAnalysis(res.skill_analysis ?? { mandatory: [], preferred: [], bonus: [] })
      setMissingFields(res.missing_fields ?? [])
      setFollowUps(res.follow_up_questions ?? [])
      setAltTitles(res.alternative_titles ?? [])
      setQuestions(res.screening_questions ?? [])
      setHonestyNote(res.honesty_note ?? '')
      setWorkMode(res.structured_jd?.work_mode ?? 'hybrid')
      if (res.structured_jd?.location) setLocation(res.structured_jd.location)

      const recRes = await phaseGService.recommendPlatforms({
        title: res.structured_jd.job_title,
        employment_type: res.structured_jd.employment_type,
        experience_level: res.structured_jd.experience_level,
        skills: res.structured_jd.required_skills ?? [],
        work_mode: res.structured_jd.work_mode ?? 'hybrid',
        location: res.structured_jd.location ?? '',
      })
      setRecommendations(recRes.recommendations ?? [])
      const topDefaults = (recRes.recommendations ?? [])
        .filter((r) => r.relevance_score >= 70 || r.slug === 'verityhire')
        .slice(0, 4)
        .map((r) => r.slug)
      setSelectedPlatforms(topDefaults.length > 0 ? topDefaults : ['verityhire'])
      setNotice('Job description draft generated! Review missing details and edit anything before saving.')
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not generate job description.'))
    } finally {
      setGenerating(false)
    }
  }

  const handleRefine = async (action: string) => {
    if (!structuredJD) return
    setError(null)
    try {
      const res = await phaseGService.improveJD(structuredJD, action)
      setStructuredJD(res.structured_jd)
      setPlainText(res.plain_text_description)
      setNotice(`Applied refinement: ${action.replace('_', ' ')}.`)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not refine job description.'))
    }
  }

  const handleSaveDraft = async () => {
    if (!structuredJD) return
    setError(null)
    setNotice(null)
    setSaving(true)
    try {
      const created = await phaseEService.createJob({
        title: structuredJD.job_title,
        description: plainText,
        responsibilities: structuredJD.responsibilities ?? [],
        required_skills: structuredJD.required_skills ?? [],
        preferred_skills: structuredJD.preferred_skills ?? [],
        experience_level: structuredJD.experience_level ?? 'entry',
        employment_type: structuredJD.employment_type ?? 'full_time',
        work_mode: workMode,
        location: location.trim() || undefined,
        openings_count: Number(openingsCount) || 1,
        application_deadline: deadline ? new Date(deadline).toISOString() : undefined,
        requires_interview: true,
      })
      setSavedJobId(created.id)
      // Persist recommendations against the saved Phase E JobPosting
      const recRes = await phaseGService.recommendPlatforms({
        title: structuredJD.job_title,
        employment_type: structuredJD.employment_type,
        experience_level: structuredJD.experience_level,
        skills: structuredJD.required_skills ?? [],
        work_mode: workMode,
        location: location.trim(),
        job_id: created.id,
      })
      setRecommendations(recRes.recommendations ?? [])
      setNotice(`Saved draft "${created.title}" to VerityHire Job Management. Select platforms below to publish.`)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not save draft job posting.'))
    } finally {
      setSaving(false)
    }
  }

  const togglePlatform = (slug: string) => {
    setSelectedPlatforms((prev) =>
      prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug],
    )
  }

  const handlePublishSelected = async () => {
    if (!savedJobId) {
      setError('Save the approved job draft first before publishing.')
      return
    }
    if (selectedPlatforms.length === 0) {
      setError('Select at least one platform to publish or prepare distribution.')
      return
    }
    if (!confirmedByHR) {
      setError('Please confirm that you have reviewed and approved this job description before publishing.')
      return
    }
    setError(null)
    setNotice(null)
    setPublishing(true)
    try {
      const res = await phaseGService.publishDistribution(savedJobId, {
        platforms: selectedPlatforms,
        confirmed_by_hr: true,
      })
      setPostings(res.postings ?? [])
      setNotice('Publishing workflow updated. External manual platforms require guided confirmation after posting.')
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not initiate publishing.'))
    } finally {
      setPublishing(false)
    }
  }

  const handleManualConfirm = async (posting: ExternalPostingItem) => {
    if (!savedJobId) return
    setError(null)
    try {
      const updated = await phaseGService.manualConfirmPosting(savedJobId, posting.id, {
        external_posting_url: manualUrls[posting.id] || undefined,
      })
      setPostings((prev) => prev.map((p) => (p.id === updated.id ? updated : p)))
      setNotice(`Marked ${posting.platform_name} as manually confirmed (not API-verified).`)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not confirm manual posting.'))
    }
  }

  return (
    <div className="animate-fade-in space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-teal">
            AI Job Creation &amp; Multi-Platform Publishing
          </p>
          <h1 className="font-display text-3xl font-semibold text-espresso">
            AI Job Creation Assistant
          </h1>
          <p className="mt-1 text-sm text-muted">
            Describe who you want to hire in plain language, review the structured draft, get
            explainable platform recommendations, and distribute from one place.
          </p>
        </div>
        <Link
          to="/hr/jobs"
          className="rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso hover:bg-beige/60"
        >
          Manage Jobs
        </Link>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div role="status" className="flex items-start gap-2 rounded-2xl border border-teal/30 bg-teal/5 px-4 py-3 text-sm text-teal">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Step 1: Natural Language Prompt */}
      <section className="editorial-card space-y-4 rounded-3xl p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label htmlFor="ai-role-prompt" className="font-heading text-xl text-espresso">
            1. Describe the person you want to hire
          </label>
          <button
            type="button"
            onClick={() => setPrompt(EXAMPLE_PROMPT)}
            className="cursor-pointer rounded-full border border-border bg-ivory px-3.5 py-1 text-xs font-medium text-teal hover:bg-beige/60"
          >
            Use Frontend Intern example
          </button>
        </div>
        <textarea
          id="ai-role-prompt"
          rows={4}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Example: I need a Frontend Developer intern who knows React, JavaScript, HTML, CSS and Tailwind CSS. They should build responsive interfaces, integrate REST APIs, collaborate with backend developers and fix UI bugs."
          className="w-full rounded-2xl border border-border bg-ivory/70 px-4 py-3 text-sm text-espresso placeholder:text-muted/70"
        />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-xs text-muted">
            Tip: Leave salary, location, or deadline blank if undecided — AI flags missing details
            instead of inventing them.
          </p>
          <button
            type="button"
            disabled={generating}
            onClick={handleGenerate}
            className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-teal px-6 py-2.5 text-sm font-semibold text-cream transition hover:bg-teal-dark disabled:opacity-60"
          >
            <Wand2 className="h-4 w-4" />
            {generating ? 'Generating…' : 'Generate Job Description'}
          </button>
        </div>
      </section>

      {/* Step 2: Structured JD Editor & Skill Intelligence */}
      {structuredJD && (
        <section className="editorial-card space-y-5 rounded-3xl p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="font-heading text-2xl text-espresso">
                2. Review &amp; Edit Job Description
              </h2>
              {honestyNote && <p className="mt-1 text-xs text-muted">{honestyNote}</p>}
            </div>
            <div className="flex flex-wrap gap-2">
              {[
                { key: 'detailed', label: 'More Detailed' },
                { key: 'concise', label: 'Concise' },
                { key: 'professional_tone', label: 'Professional Tone' },
                { key: 'add_responsibilities', label: 'Add Responsibilities' },
                { key: 'improve_skills', label: 'Improve Skills' },
              ].map((btn) => (
                <button
                  key={btn.key}
                  type="button"
                  onClick={() => handleRefine(btn.key)}
                  className="cursor-pointer rounded-full border border-border bg-cream px-3 py-1 text-xs font-medium text-espresso hover:bg-beige/60"
                >
                  {btn.label}
                </button>
              ))}
              <button
                type="button"
                onClick={handleGenerate}
                className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-teal/30 bg-teal/5 px-3 py-1 text-xs font-semibold text-teal"
              >
                <RefreshCw className="h-3 w-3" />
                Regenerate
              </button>
            </div>
          </div>

          {missingFields.length > 0 && (
            <div className="rounded-2xl border border-terracotta/30 bg-terracotta/5 p-4 text-xs text-terracotta">
              <p className="font-semibold">Missing details needing HR input (not invented):</p>
              <ul className="mt-1.5 list-disc space-y-0.5 pl-4">
                {followUps.map((q) => (
                  <li key={q}>{q}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            <label className="block space-y-1 text-xs lg:col-span-2">
              <span className="font-semibold text-espresso">Job Title</span>
              <input
                value={structuredJD.job_title ?? ''}
                onChange={(e) => setStructuredJD({ ...structuredJD, job_title: e.target.value })}
                className="w-full rounded-xl border border-border bg-ivory/70 px-3 py-2 text-sm"
              />
            </label>
            <label className="block space-y-1 text-xs">
              <span className="font-semibold text-espresso">Work Mode</span>
              <select
                value={workMode}
                onChange={(e) => setWorkMode(e.target.value)}
                className="w-full rounded-xl border border-border bg-cream px-3 py-2 text-sm"
              >
                <option value="hybrid">Hybrid</option>
                <option value="remote">Remote</option>
                <option value="onsite">Onsite</option>
              </select>
            </label>
            <label className="block space-y-1 text-xs">
              <span className="font-semibold text-espresso">Location</span>
              <input
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="City / Remote"
                className="w-full rounded-xl border border-border bg-ivory/70 px-3 py-2 text-sm"
              />
            </label>
            <label className="block space-y-1 text-xs">
              <span className="font-semibold text-espresso">Openings</span>
              <input
                type="number"
                min={1}
                value={openingsCount}
                onChange={(e) => setOpeningsCount(Number(e.target.value))}
                className="w-full rounded-xl border border-border bg-ivory/70 px-3 py-2 text-sm"
              />
            </label>
            <label className="block space-y-1 text-xs">
              <span className="font-semibold text-espresso">Application Deadline</span>
              <input
                type="date"
                value={deadline}
                onChange={(e) => setDeadline(e.target.value)}
                className="w-full rounded-xl border border-border bg-ivory/70 px-3 py-2 text-sm"
              />
            </label>
          </div>

          {altTitles.length > 0 && (
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="font-medium text-muted">Alternative titles:</span>
              {altTitles.map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setStructuredJD({ ...structuredJD, job_title: t })}
                  className="cursor-pointer rounded-full bg-ivory px-3 py-1 font-medium text-espresso hover:bg-beige"
                >
                  {t}
                </button>
              ))}
            </div>
          )}

          {/* Skill Classification */}
          <div className="grid gap-4 md:grid-cols-3">
            {[
              { title: 'Mandatory Skills', list: skillAnalysis.mandatory, badge: 'bg-teal/15 text-teal' },
              { title: 'Preferred Skills', list: skillAnalysis.preferred, badge: 'bg-terracotta/15 text-terracotta' },
              { title: 'Bonus Skills', list: skillAnalysis.bonus, badge: 'bg-beige text-espresso' },
            ].map((group) => (
              <div key={group.title} className="rounded-2xl border border-border/70 bg-ivory/60 p-4">
                <p className="text-xs font-bold uppercase tracking-wider text-espresso">
                  {group.title}
                </p>
                <ul className="mt-2.5 space-y-2 text-xs">
                  {group.list.map((item) => (
                    <li key={item.skill}>
                      <span className={`inline-block rounded-full px-2 py-0.5 font-semibold ${group.badge}`}>
                        {item.skill}
                      </span>
                      <p className="mt-0.5 text-[11px] text-muted">{item.reason}</p>
                    </li>
                  ))}
                  {group.list.length === 0 && (
                    <li className="text-muted">None inferred yet.</li>
                  )}
                </ul>
              </div>
            ))}
          </div>

          <label className="block space-y-1.5 text-xs">
            <span className="font-semibold text-espresso">Editable Job Description</span>
            <textarea
              rows={10}
              value={plainText}
              onChange={(e) => setPlainText(e.target.value)}
              className="w-full rounded-2xl border border-border bg-ivory/70 px-4 py-3 font-mono text-xs leading-relaxed text-espresso"
            />
          </label>

          {questions.length > 0 && (
            <div className="rounded-2xl border border-border/70 bg-ivory/50 p-4">
              <p className="text-xs font-semibold text-espresso">
                Suggested Screening Questions (HR approval required — never auto-rejects)
              </p>
              <ul className="mt-2 space-y-2 text-xs">
                {questions.map((q, idx) => (
                  <li key={q.question} className="flex items-start gap-2">
                    <input
                      type="checkbox"
                      checked={q.hr_approved}
                      onChange={() =>
                        setQuestions((prev) =>
                          prev.map((item, i) =>
                            i === idx ? { ...item, hr_approved: !item.hr_approved } : item,
                          ),
                        )
                      }
                      className="mt-0.5 h-3.5 w-3.5 accent-teal"
                    />
                    <span>
                      <strong className="uppercase text-muted">[{q.category}]</strong> {q.question}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex justify-end">
            <button
              type="button"
              disabled={saving}
              onClick={handleSaveDraft}
              className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-terracotta px-6 py-2.5 text-sm font-semibold text-cream hover:bg-terracotta-dark disabled:opacity-60"
            >
              <Sparkles className="h-4 w-4" />
              {saving ? 'Saving Draft…' : savedJobId ? 'Save Updated Draft' : 'Save Draft & Prepare Publishing'}
            </button>
          </div>
        </section>
      )}

      {/* Step 3: AI Platform Recommender */}
      {recommendations.length > 0 && (
        <section className="editorial-card space-y-5 rounded-3xl p-6">
          <div>
            <h2 className="flex items-center gap-2 font-heading text-2xl text-espresso">
              <Globe2 className="h-5 w-5 text-teal" />
              3. Recommended Recruitment Platforms
            </h2>
            <p className="mt-1 text-xs text-muted">
              Explainable fit scores reflect role alignment only — not audience stats or guaranteed
              applications. API availability is shown honestly for each platform.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {recommendations.map((rec) => {
              const checked = selectedPlatforms.includes(rec.slug)
              return (
                <article
                  key={rec.slug}
                  className={`flex flex-col justify-between rounded-2xl border p-4 transition ${
                    checked ? 'border-teal bg-teal/5' : 'border-border bg-ivory/60'
                  }`}
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <label className="flex cursor-pointer items-center gap-2">
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => togglePlatform(rec.slug)}
                          className="h-4 w-4 accent-teal"
                        />
                        <span className="font-heading text-lg text-espresso">{rec.name}</span>
                      </label>
                      <span className="rounded-full bg-cream px-2.5 py-0.5 text-xs font-bold text-teal">
                        {rec.relevance_score}%
                      </span>
                    </div>

                    <div className="mt-2 flex flex-wrap gap-1.5 text-[10px]">
                      <span
                        className={`rounded-full px-2 py-0.5 font-semibold ${
                          rec.supports_direct_api
                            ? 'bg-teal/15 text-teal'
                            : 'bg-terracotta/15 text-terracotta'
                        }`}
                      >
                        {rec.supports_direct_api ? 'Direct Publish' : 'Manual Assisted'}
                      </span>
                      <span className="rounded-full bg-beige/70 px-2 py-0.5 font-medium text-espresso">
                        {rec.slug === 'verityhire' ? 'Built-in' : 'Partner API N/A'}
                      </span>
                    </div>

                    <p className="mt-2 text-xs leading-relaxed text-espresso">{rec.rationale}</p>
                    <p className="mt-1.5 text-[11px] text-muted">{rec.api_eligibility_note}</p>
                  </div>

                  <div className="mt-3 flex items-center justify-between border-t border-border/60 pt-2.5 text-[11px]">
                    <span className="text-muted">Fit: {rec.suitable_job_types.slice(0, 2).join(', ')}</span>
                    {rec.slug !== 'verityhire' && (
                      <a
                        href={rec.official_posting_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 font-semibold text-teal hover:underline"
                      >
                        Official Page
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                </article>
              )
            })}
          </div>

          {/* Step 4: Publish Confirmation */}
          <div className="rounded-2xl border border-border bg-ivory/75 p-4">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <label className="flex cursor-pointer items-center gap-2 text-xs font-medium text-espresso">
                <input
                  type="checkbox"
                  checked={confirmedByHR}
                  onChange={(e) => setConfirmedByHR(e.target.checked)}
                  className="h-4 w-4 accent-teal"
                />
                I have reviewed and approve publishing this job to the selected platform(s).
              </label>
              <button
                type="button"
                disabled={publishing || !savedJobId}
                onClick={handlePublishSelected}
                className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-teal px-6 py-2.5 text-sm font-semibold text-cream hover:bg-teal-dark disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
                {publishing ? 'Publishing…' : `Publish Selected (${selectedPlatforms.length})`}
              </button>
            </div>
            {!savedJobId && (
              <p className="mt-2 text-[11px] text-terracotta">
                Save the draft in Step 2 above to unlock publishing.
              </p>
            )}
          </div>
        </section>
      )}

      {/* Step 5: Assisted Publishing & External Posting Tracker */}
      {postings.length > 0 && (
        <section className="editorial-card space-y-4 rounded-3xl p-6">
          <div>
            <h2 className="font-heading text-2xl text-espresso">
              4. Publishing Center &amp; Assisted Copy
            </h2>
            <p className="text-xs text-muted">
              Opening an external site does not publish automatically. Paste the final link below to
              confirm manual publication (recorded honestly as <strong>manually_confirmed</strong>,
              not API-verified).
            </p>
          </div>

          <div className="space-y-4">
            {postings.map((p) => (
              <article key={p.id} className="rounded-2xl border border-border bg-ivory/70 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="font-heading text-lg text-espresso">{p.platform_name}</h3>
                    <span className="inline-block rounded-full bg-cream px-2.5 py-0.5 text-[11px] font-semibold capitalize text-teal">
                      {p.status.replace(/_/g, ' ')}
                    </span>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => copyText(`title-${p.id}`, p.formatted_title)}
                      className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-border bg-cream px-3 py-1 text-xs font-medium text-espresso"
                    >
                      {copiedKey === `title-${p.id}` ? <Check className="h-3 w-3 text-teal" /> : <ClipboardCopy className="h-3 w-3" />}
                      Copy Title
                    </button>
                    <button
                      type="button"
                      onClick={() => copyText(`desc-${p.id}`, p.formatted_description)}
                      className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-border bg-cream px-3 py-1 text-xs font-medium text-espresso"
                    >
                      {copiedKey === `desc-${p.id}` ? <Check className="h-3 w-3 text-teal" /> : <ClipboardCopy className="h-3 w-3" />}
                      Copy Description
                    </button>
                    {p.official_posting_url && p.platform_slug !== 'verityhire' && (
                      <a
                        href={p.official_posting_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 rounded-full bg-terracotta px-3.5 py-1 text-xs font-semibold text-cream"
                      >
                        Publish Manually on {p.platform_name}
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                </div>

                {p.status === 'manual_publishing_required' && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    <input
                      value={manualUrls[p.id] ?? ''}
                      onChange={(e) => setManualUrls((prev) => ({ ...prev, [p.id]: e.target.value }))}
                      placeholder={`Paste live ${p.platform_name} job URL (optional)…`}
                      className="min-w-[240px] flex-1 rounded-full border border-border bg-cream px-3.5 py-1.5 text-xs"
                    />
                    <button
                      type="button"
                      onClick={() => handleManualConfirm(p)}
                      className="cursor-pointer rounded-full bg-teal px-4 py-1.5 text-xs font-semibold text-cream"
                    >
                      Confirm Manually Published
                    </button>
                  </div>
                )}
              </article>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
