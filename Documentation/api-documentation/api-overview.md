# VerityHire — API Overview (Phase A + B)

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
