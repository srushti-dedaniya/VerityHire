import { AlertCircle, CheckCircle2, PlusSquare } from 'lucide-react'
import { type FormEvent, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseEService } from '@/services/phaseEService'

export default function CreateJob() {
  const navigate = useNavigate()
  const [title, setTitle] = useState('')
  const [companyName, setCompanyName] = useState('')
  const [department, setDepartment] = useState('')
  const [location, setLocation] = useState('')
  const [workMode, setWorkMode] = useState('hybrid')
  const [employmentType, setEmploymentType] = useState('full_time')
  const [experienceLevel, setExperienceLevel] = useState('entry')
  const [openingsCount, setOpeningsCount] = useState(1)
  const [salaryMin, setSalaryMin] = useState('')
  const [salaryMax, setSalaryMax] = useState('')
  const [deadline, setDeadline] = useState('')
  const [requiredSkills, setRequiredSkills] = useState('')
  const [preferredSkills, setPreferredSkills] = useState('')
  const [description, setDescription] = useState('')
  const [minQualifications, setMinQualifications] = useState('')
  const [degreeRequirements, setDegreeRequirements] = useState('')
  const [requiresAssessment, setRequiresAssessment] = useState(false)
  const [requiresInterview, setRequiresInterview] = useState(true)
  const [publishNow, setPublishNow] = useState(false)

  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)

  const splitSkills = (raw: string) =>
    raw
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    setSuccess(null)
    if (title.trim().length < 2) {
      setError('Please enter a valid job title.')
      return
    }
    if (description.trim().length < 20) {
      setError('Job description must be at least 20 characters.')
      return
    }

    setSubmitting(true)
    try {
      const payload: Record<string, unknown> = {
        title: title.trim(),
        company_name: companyName.trim() || undefined,
        department: department.trim() || undefined,
        location: location.trim() || undefined,
        work_mode: workMode,
        employment_type: employmentType,
        experience_level: experienceLevel,
        openings_count: Number(openingsCount) || 1,
        salary_min: salaryMin ? Number(salaryMin) : undefined,
        salary_max: salaryMax ? Number(salaryMax) : undefined,
        application_deadline: deadline ? new Date(deadline).toISOString() : undefined,
        required_skills: splitSkills(requiredSkills),
        preferred_skills: splitSkills(preferredSkills),
        description: description.trim(),
        min_qualifications: minQualifications.trim() || undefined,
        degree_requirements: degreeRequirements.trim() || undefined,
        requires_assessment: requiresAssessment,
        requires_interview: requiresInterview,
      }
      const created = await phaseEService.createJob(payload)
      if (publishNow && created?.id) {
        await phaseEService.publishJob(created.id)
        setSuccess(`Published "${created.title}". Redirecting to Job Management…`)
      } else {
        setSuccess(`Saved draft "${created.title}". Redirecting to Job Management…`)
      }
      setTimeout(() => navigate('/hr/jobs'), 800)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not create job posting.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-teal">
            Recruitment Pipeline
          </p>
          <h1 className="font-display text-3xl font-semibold text-espresso">Create Job Posting</h1>
          <p className="mt-1 text-sm text-muted">
            Save a draft or publish immediately so eligible students can discover and apply.
          </p>
        </div>
        <Link
          to="/hr/jobs"
          className="rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso transition hover:bg-beige/60"
        >
          Back to Jobs
        </Link>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {success && (
        <div role="status" className="flex items-start gap-2 rounded-2xl border border-teal/30 bg-teal/5 px-4 py-3 text-sm text-teal">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{success}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="editorial-card space-y-5 rounded-3xl p-6 lg:p-8">
        <div className="grid gap-4 md:grid-cols-2">
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Job Title *</span>
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Junior Full-Stack Engineer"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Company Name (optional)</span>
            <input
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder="Defaults to your recruiter profile"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Department</span>
            <input
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              placeholder="Engineering, Product, Data…"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Work Location</span>
            <input
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="Bengaluru, Remote, etc."
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Work Mode</span>
            <select
              value={workMode}
              onChange={(e) => setWorkMode(e.target.value)}
              className="w-full rounded-xl border border-border bg-cream px-3 py-2.5 text-sm"
            >
              <option value="hybrid">Hybrid</option>
              <option value="remote">Remote</option>
              <option value="onsite">Onsite</option>
            </select>
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Employment Type</span>
            <select
              value={employmentType}
              onChange={(e) => setEmploymentType(e.target.value)}
              className="w-full rounded-xl border border-border bg-cream px-3 py-2.5 text-sm"
            >
              <option value="full_time">Full Time</option>
              <option value="internship">Internship</option>
              <option value="part_time">Part Time</option>
              <option value="contract">Contract</option>
            </select>
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Experience Level</span>
            <select
              value={experienceLevel}
              onChange={(e) => setExperienceLevel(e.target.value)}
              className="w-full rounded-xl border border-border bg-cream px-3 py-2.5 text-sm"
            >
              <option value="entry">Entry Level</option>
              <option value="mid">Mid Level</option>
              <option value="senior">Senior Level</option>
            </select>
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Openings</span>
            <input
              type="number"
              min={1}
              max={500}
              value={openingsCount}
              onChange={(e) => setOpeningsCount(Number(e.target.value))}
              className="w-full rounded-xl border border-border bg-ivory/60 px-3 py-2.5 text-sm"
            />
          </label>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Salary Min (INR, optional)</span>
            <input
              type="number"
              min={0}
              value={salaryMin}
              onChange={(e) => setSalaryMin(e.target.value)}
              placeholder="e.g. 600000"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Salary Max (INR, optional)</span>
            <input
              type="number"
              min={0}
              value={salaryMax}
              onChange={(e) => setSalaryMax(e.target.value)}
              placeholder="e.g. 1200000"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Application Deadline</span>
            <input
              type="datetime-local"
              value={deadline}
              onChange={(e) => setDeadline(e.target.value)}
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Required Skills (comma-separated)</span>
            <input
              value={requiredSkills}
              onChange={(e) => setRequiredSkills(e.target.value)}
              placeholder="Python, React, PostgreSQL"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Preferred Skills (comma-separated)</span>
            <input
              value={preferredSkills}
              onChange={(e) => setPreferredSkills(e.target.value)}
              placeholder="Docker, AWS, TypeScript"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Minimum Qualifications</span>
            <input
              value={minQualifications}
              onChange={(e) => setMinQualifications(e.target.value)}
              placeholder="Solid fundamentals in data structures & APIs"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Degree Requirements</span>
            <input
              value={degreeRequirements}
              onChange={(e) => setDegreeRequirements(e.target.value)}
              placeholder="B.Tech / B.E. / MCA or equivalent experience"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
        </div>

        <label className="block space-y-1.5 text-sm">
          <span className="font-medium text-espresso">Job Description *</span>
          <textarea
            required
            rows={6}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe role scope, key responsibilities, stack, and evaluation criteria…"
            className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
          />
        </label>

        <div className="flex flex-wrap gap-6 rounded-2xl border border-border/70 bg-ivory/60 p-4 text-sm">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={requiresAssessment}
              onChange={(e) => setRequiresAssessment(e.target.checked)}
              className="h-4 w-4 accent-teal"
            />
            <span>Requires coding assessment</span>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={requiresInterview}
              onChange={(e) => setRequiresInterview(e.target.checked)}
              className="h-4 w-4 accent-teal"
            />
            <span>Requires interview</span>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={publishNow}
              onChange={(e) => setPublishNow(e.target.checked)}
              className="h-4 w-4 accent-terracotta"
            />
            <span className="font-medium text-terracotta">Publish immediately</span>
          </label>
        </div>

        <div className="flex justify-end gap-3">
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-teal px-6 py-2.5 text-sm font-semibold text-cream transition hover:bg-teal-dark disabled:opacity-60"
          >
            <PlusSquare className="h-4 w-4" />
            {submitting ? 'Saving…' : publishNow ? 'Create & Publish Job' : 'Save Draft Job'}
          </button>
        </div>
      </form>
    </div>
  )
}
