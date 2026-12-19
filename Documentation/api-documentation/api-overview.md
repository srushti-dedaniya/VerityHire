# VerityHire — API Overview (Phases A–G)

Base prefix: `/api/v1` · OpenAPI docs: `http://localhost:8000/docs`

## Phase A: Health, Auth, Users & Profiles

- `GET /`, `GET /api/v1/health`
- `POST /api/v1/auth/register/student`, `POST /api/v1/auth/register/hr`
- `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`
- `POST /api/v1/auth/forgot-password`, `POST /api/v1/auth/reset-password`
- `GET /api/v1/users/me`, `PUT /api/v1/users/me`
- `GET /api/v1/student/profile`, `PUT /api/v1/student/profile` (`STUDENT` only)
- `GET /api/v1/recruiter/profile`, `PUT /api/v1/recruiter/profile` (`HR` only)

## Phase B: Resumes (`/api/v1/resumes`)

- `POST /api/v1/resumes/upload` — Validate, SHA-256 deduplicate, store privately, and parse PDF/DOCX
- `GET /api/v1/resumes/` — List authenticated user's resumes
- `GET /api/v1/resumes/{resume_id}` — Fetch parsed resume & extracted text (owner only)
- `DELETE /api/v1/resumes/{resume_id}` — Delete record and private stored file (owner only)

## Phase B: Job Descriptions (`/api/v1/jobs`)

- `POST /api/v1/jobs/parse-description` — Parse pasted JD text
- `POST /api/v1/jobs/parse-file` — Parse PDF/DOCX JD file
- `POST /api/v1/jobs/` — Save structured JD
- `GET /api/v1/jobs/` — List owned JDs
- `GET /api/v1/jobs/{job_id}` — Get single owned JD

## Phase B: Student Analysis (`/api/v1/analysis`)

- `POST /api/v1/analysis/student` — Run hybrid analysis (`STUDENT` only)
- `GET /api/v1/analysis/student/history` — Analysis history (`STUDENT` only)
- `GET /api/v1/analysis/{analysis_id}` — Full explainable result + evidence + issues (owner only)
- `POST /api/v1/analysis/{analysis_id}/improve` — Regenerate grounded suggestions
- `PATCH /api/v1/analysis/{analysis_id}/suggestions/{suggestion_id}` — Accept / reject suggestion
- `GET /api/v1/analysis/{analysis_id}/report` — Download generated PDF report

## Phase B: HR Batch Screening (`/api/v1/screening` — `HR` only)

- `GET /api/v1/screening/` — List recruiter's batch sessions
- `POST /api/v1/screening/create` — Create screening batch with JD
- `POST /api/v1/screening/{batch_id}/upload` — Upload multiple resumes (max 50/batch, 10 MB/file)
- `POST /api/v1/screening/{batch_id}/process` — Run analysis via FastAPI `BackgroundTasks` (supports `?sync=true`)
- `GET /api/v1/screening/{batch_id}/status` — Live batch progress counts
- `GET /api/v1/screening/{batch_id}/results` — Ranked results with `search`, `sort`, `filter_by`, `page`, `page_size`
- `GET /api/v1/screening/{batch_id}/candidates/{candidate_id}` — Individual candidate evidence & interview discussion topics
- `GET /api/v1/screening/{batch_id}/compare?candidate_ids=a,b` — Compare 2–4 candidates
- `GET /api/v1/screening/{batch_id}/export` — Download CSV export

## Phase C: Skill Gaps, GitHub, Evidence & Roadmaps

- **Skills (`STUDENT`):** `POST /api/v1/skills/analyze-gaps`, `GET /api/v1/skills/gap-analysis/{analysis_id}`, `GET /api/v1/skills/my-skills`, `GET /api/v1/skills/{skill_name}/details`
- **GitHub (`STUDENT`):** `GET /api/v1/github/connect`, `GET /api/v1/github/callback`, `GET /api/v1/github/account`, `GET /api/v1/github/repositories`, `POST /api/v1/github/repositories/analyze`, `GET /api/v1/github/repositories/{repository_id}/evidence`, `PATCH /api/v1/github/repositories/{repository_id}/share`, `DELETE /api/v1/github/disconnect`
- **Evidence (`STUDENT`):** `POST /api/v1/evidence/project/verify`, `GET /api/v1/evidence/projects`, `GET /api/v1/evidence/projects/{project_id}`, `POST /api/v1/evidence/certificates/upload`, `POST /api/v1/evidence/certificates/verify`, `GET /api/v1/evidence/certificates`, `GET /api/v1/evidence/dashboard`
- **Roadmaps (`STUDENT`):** `POST /api/v1/roadmaps/generate`, `GET /api/v1/roadmaps/`, `GET /api/v1/roadmaps/{roadmap_id}`, `PUT /api/v1/roadmaps/{roadmap_id}`, `PATCH /api/v1/roadmaps/{roadmap_id}/tasks/{task_id}`, `GET /api/v1/roadmaps/{roadmap_id}/progress`, `POST /api/v1/roadmaps/{roadmap_id}/regenerate`
- **HR Consent-Scoped Evidence (`HR`):** `GET /api/v1/hr/candidates/{candidate_id}/evidence` (excludes unshared evidence, private repos, roadmaps, and personal notes)

## Phase D: Coding Assessments, WebRTC Interviews & AI Analysis

- **HR Assessment Builder:** `POST/GET /api/v1/assessments/`, `GET/PUT/DELETE /api/v1/assessments/{id}`, `POST /api/v1/assessments/generate-questions`, `POST /api/v1/assessments/{id}/questions`, `PUT /api/v1/assessments/{id}/publish`, `POST /api/v1/assessments/{id}/assign`, `GET /api/v1/assessments/{id}/assignments`
- **Student Assessments:** `GET /api/v1/student/assessments`, `GET /api/v1/student/assessments/{assignment_id}`, `POST .../start`, `POST .../events`, `POST .../submit`, `GET .../result`
- **Code Execution (Judge0 adapter):** `GET /api/v1/code/provider-status`, `POST /api/v1/code/run`, `POST /api/v1/code/submit`, `GET /api/v1/code/submissions/{id}`
- **Interviews & WebRTC:** `POST/GET /api/v1/interviews/`, `GET /api/v1/interviews/{id}`, `PUT .../notes`, `POST .../accept`, `POST .../reschedule`, `POST .../cancel`, `POST .../join`, `WS /api/v1/interviews/{id}/signaling`
- **Consent & Recording:** `POST /api/v1/interviews/{id}/consent`, `POST .../recording/start`, `POST .../recording/stop`, `GET .../recording`
- **Transcription & AI Rubric:** `POST/GET /api/v1/interviews/{id}/transcript|transcribe`, `POST/GET /api/v1/interviews/{id}/analyze|analysis`
- **Unified Report (`HR`):** `GET /api/v1/hr/candidates/{candidate_id}/assessment-report`, `GET .../assessment-history`

## Phase E: Recruitment Pipeline, Jobs, Notifications, Analytics & Offers

*(Coexists with Phase B `/api/v1/jobs/` JD endpoints without conflict.)*

- **HR Job Postings (`HR`):** `POST/GET /api/v1/hr/jobs/`, `PUT/DELETE /api/v1/hr/jobs/{job_id}`, `POST /api/v1/hr/jobs/{job_id}/{publish|pause|close|archive|duplicate}`
- **Student Job Discovery & Bookmarks:** `GET /api/v1/job-postings/` (search, location, work_mode, employment_type, experience_level, skill, sort `newest|deadline|relevance`, pagination), `GET /api/v1/job-postings/{job_id}`, `POST/DELETE /api/v1/student/saved-jobs/{job_id}`, `GET /api/v1/student/saved-jobs/`
- **Applications & Kanban Pipeline:**
  - Student: `POST /api/v1/applications/`, `GET /api/v1/student/applications/`, `GET /api/v1/student/applications/{id}`, `POST /api/v1/student/applications/{id}/withdraw`
  - HR: `GET /api/v1/hr/jobs/{job_id}/applications`, `GET /api/v1/hr/applications/{id}`, `POST /api/v1/hr/applications/{id}/status` (validates transitions; backward moves require reason), `POST /api/v1/hr/applications/{id}/notes`, `POST /api/v1/hr/applications/{id}/link-assessment`, `POST /api/v1/hr/applications/{id}/link-interview`
- **Notifications (DB-backed):** `GET /api/v1/notifications/`, `GET /api/v1/notifications/unread-count`, `POST /api/v1/notifications/{id}/read`, `POST /api/v1/notifications/read-all`, `DELETE /api/v1/notifications/{id}`
- **HR Hiring Analytics (`HR`):** `GET /api/v1/hr/analytics/{overview|applications|pipeline|conversion}` (scoped strictly to owning recruiter)
- **Offers:** `POST /api/v1/hr/applications/{application_id}/offers`, `GET /api/v1/hr/offers/`, `GET /api/v1/student/offers/`, `GET /api/v1/offers/{offer_id}`, `POST /api/v1/student/offers/{offer_id}/{accept|decline}`, `POST /api/v1/hr/offers/{offer_id}/withdraw`

## Phase G: AI Job Assistant, Platform Recommender & Multi-Platform Publishing (`HR` only)

- **AI Job Assistant:** `POST /api/v1/hr/ai/jobs/{generate|improve|suggest-titles|screening-questions|recommend-platforms}`
- **Platforms & OAuth:** `GET /api/v1/hr/platforms/`, `GET /api/v1/hr/platforms/connections`, `GET /api/v1/hr/platforms/{platform}/connect`, `GET /api/v1/hr/platforms/{platform}/callback`, `DELETE /api/v1/hr/platforms/{platform}/connection`
- **Multi-Platform Distribution:** `POST /api/v1/hr/jobs/{job_id}/distribution/{preview|publish}`, `GET /api/v1/hr/jobs/{job_id}/distribution`, `GET /api/v1/hr/jobs/{job_id}/distribution/history`, `POST /api/v1/hr/jobs/{job_id}/distribution/{posting_id}/{manual-confirm|retry|close}`, `POST /api/v1/hr/applications/{application_id}/source`
