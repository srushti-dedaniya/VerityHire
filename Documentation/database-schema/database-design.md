# VerityHire — Database Design (Phase A + B + C)

- **Database:** PostgreSQL `17.5` (`verityhire` dev DB, `verityhire_test` isolated pytest DB)
- **Migration Head:** `4fd2e4f7c9d8_phase_c_skills_evidence_roadmaps` (revises `5722c5447a97_phase_b_resume_intelligence`)
- **Total Tables:** **26** (25 application tables + `alembic_version`)

## Phase A Tables
`users`, `student_profiles`, `companies`, `recruiter_profiles`, `user_sessions`, `refresh_tokens`, `password_reset_tokens`, `audit_logs`

## Phase B Tables
`resumes`, `job_descriptions`, `analyses`, `batch_screenings`, `candidate_analyses`, `skill_evidences`, `resume_issues`

## Phase C Tables

| Table | Purpose |
| --- | --- |
| `skill_gap_analyses` | 7-category skill gap output + proficiency summaries linked to JD/Analysis |
| `oauth_states` | Single-use SHA-256-hashed CSRF state tokens for GitHub OAuth |
| `github_connections` | Connected GitHub account metadata + **Fernet-encrypted** access token |
| `verified_repositories` | Analyzed GitHub repository metadata, README summary, detected tech, `shared_with_hr` flag |
| `project_evidences` | SSRF-checked project URL reachability & metadata snapshot, `shared_with_hr` flag |
| `certificate_evidences` | Private uploaded certificate metadata, extracted ID/skills, honest unconfirmed status, `shared_with_hr` flag |
| `learning_roadmaps` | Private student-owned learning plans |
| `roadmap_weeks` | Weekly milestone groups inside a roadmap |
| `roadmap_tasks` | Actionable tasks with verified official documentation links |
| `roadmap_progress` | Private student notes, attached evidence, and completion status |
