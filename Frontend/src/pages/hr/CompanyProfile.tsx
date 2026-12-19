import { AlertCircle, Building2, CheckCircle2, Save } from 'lucide-react'
import { type FormEvent, useEffect, useState } from 'react'
import { useAuth } from '@/context/AuthContext'
import { apiClient, extractApiErrorMessage } from '@/services/api/client'

export default function CompanyProfile() {
  const { user, recruiterProfile, refreshProfile } = useAuth()
  const [companyName, setCompanyName] = useState('')
  const [companyWebsite, setCompanyWebsite] = useState('')
  const [industry, setIndustry] = useState('')
  const [companySize, setCompanySize] = useState('')
  const [designation, setDesignation] = useState('')
  const [department, setDepartment] = useState('')
  const [location, setLocation] = useState('')
  const [phoneNumber, setPhoneNumber] = useState('')
  const [linkedinUrl, setLinkedinUrl] = useState('')
  const [companyDescription, setCompanyDescription] = useState('')
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!recruiterProfile) return
    setCompanyName(recruiterProfile.company_name ?? '')
    setCompanyWebsite(recruiterProfile.company_website ?? '')
    setIndustry(recruiterProfile.industry ?? '')
    setCompanySize(recruiterProfile.company_size ?? '')
    setDesignation(recruiterProfile.designation ?? '')
    setDepartment(recruiterProfile.department ?? '')
    setLocation(recruiterProfile.location ?? '')
    setPhoneNumber(recruiterProfile.phone_number ?? '')
    setLinkedinUrl(recruiterProfile.linkedin_url ?? '')
    setCompanyDescription(recruiterProfile.company_description ?? '')
  }, [recruiterProfile])

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    setMessage(null)
    setSaving(true)
    try {
      await apiClient.put('/recruiter/profile', {
        company_name: companyName.trim() || undefined,
        company_website: companyWebsite.trim() || null,
        industry: industry.trim() || null,
        company_size: companySize.trim() || null,
        designation: designation.trim() || null,
        department: department.trim() || null,
        location: location.trim() || null,
        phone_number: phoneNumber.trim() || null,
        linkedin_url: linkedinUrl.trim() || null,
        company_description: companyDescription.trim() || null,
      })
      await refreshProfile()
      setMessage('Company profile saved successfully.')
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not save company profile.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-teal">
            Organization
          </p>
          <h1 className="font-display text-3xl font-semibold text-espresso">Company Profile</h1>
          <p className="mt-1 text-sm text-muted">
            Keep your organization details up to date for job postings and candidate invitations.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-teal/10 px-3.5 py-1.5 text-xs font-semibold text-teal">
          <Building2 className="h-3.5 w-3.5" />
          {user?.email}
        </span>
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

      <form onSubmit={handleSubmit} className="editorial-card space-y-5 rounded-3xl p-6 lg:p-8">
        <div className="grid gap-4 md:grid-cols-2">
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Company Name *</span>
            <input
              required
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Industry</span>
            <input
              value={industry}
              onChange={(e) => setIndustry(e.target.value)}
              placeholder="Software, FinTech, Healthcare…"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Company Website</span>
            <input
              value={companyWebsite}
              onChange={(e) => setCompanyWebsite(e.target.value)}
              placeholder="https://company.com"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Company Size</span>
            <select
              value={companySize}
              onChange={(e) => setCompanySize(e.target.value)}
              className="w-full rounded-xl border border-border bg-cream px-3.5 py-2.5 text-sm"
            >
              <option value="">Select size</option>
              <option value="1-10">1–10 employees</option>
              <option value="11-50">11–50 employees</option>
              <option value="51-200">51–200 employees</option>
              <option value="201-1000">201–1,000 employees</option>
              <option value="1000+">1,000+ employees</option>
            </select>
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Your Designation</span>
            <input
              value={designation}
              onChange={(e) => setDesignation(e.target.value)}
              placeholder="Talent Lead, Engineering Manager…"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Department</span>
            <input
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              placeholder="People & Talent"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">Location / HQ</span>
            <input
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="Bengaluru, India"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span className="font-medium text-espresso">LinkedIn URL</span>
            <input
              value={linkedinUrl}
              onChange={(e) => setLinkedinUrl(e.target.value)}
              placeholder="https://linkedin.com/company/…"
              className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
            />
          </label>
        </div>

        <label className="block space-y-1.5 text-sm">
          <span className="font-medium text-espresso">Phone Number</span>
          <input
            value={phoneNumber}
            onChange={(e) => setPhoneNumber(e.target.value)}
            placeholder="+91 …"
            className="w-full max-w-sm rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
          />
        </label>

        <label className="block space-y-1.5 text-sm">
          <span className="font-medium text-espresso">About Your Company</span>
          <textarea
            rows={4}
            value={companyDescription}
            onChange={(e) => setCompanyDescription(e.target.value)}
            placeholder="Share your team mission, engineering culture, and what candidates can expect…"
            className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
          />
        </label>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-teal px-6 py-2.5 text-sm font-semibold text-cream transition hover:bg-teal-dark disabled:opacity-60"
          >
            <Save className="h-4 w-4" />
            {saving ? 'Saving…' : 'Save Profile'}
          </button>
        </div>
      </form>
    </div>
  )
}
