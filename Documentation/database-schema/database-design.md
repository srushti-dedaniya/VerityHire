# VerityHire — Database Design (Phases A + B + C + D + E)

- **Database:** PostgreSQL `17.5` (`verityhire` dev DB, `verityhire_test` isolated pytest DB)
- **Migration Head:** `34e42f695505_phase_e_recruitment_pipeline` (revises `3ebaad694bcf_phase_d_assessments_interviews`)
- **Total Tables:** **51** (50 application tables + `alembic_version`)

- **Phase A (8):** `users`, `student_profiles`, `companies`, `recruiter_profiles`, `user_sessions`, `refresh_tokens`, `password_reset_tokens`, `audit_logs`
- **Phase B (7):** `resumes`, `job_descriptions`, `analyses`, `batch_screenings`, `candidate_analyses`, `skill_evidences`, `resume_issues`
- **Phase C (10):** `skill_gap_analyses`, `oauth_states`, `github_connections`, `verified_repositories`, `project_evidences`, `certificate_evidences`, `learning_roadmaps`, `roadmap_weeks`, `roadmap_tasks`, `roadmap_progress`
- **Phase D (16):** `assessments`, `assessment_questions`, `assessment_test_cases` *(Fernet-encrypted inputs/outputs)*, `assessment_assignments`, `assessment_sessions`, `code_submissions` *(code stored privately on disk)*, `test_case_results`, `assessment_integrity_events`, `interviews`, `interview_participants`, `interview_consents`, `interview_questions`, `interview_recordings` *(metadata only; binary never in PG)*, `interview_transcripts`, `interview_evaluations`, `candidate_assessment_summaries`
- **Phase E (9):** `job_postings` *(distinct from Phase B `job_descriptions`, linked via optional FK)*, `saved_jobs` *(unique `(student_id, job_id)`)*, `job_applications` *(unique `(job_id, candidate_id)` & `reference_id`, links Phase B analysis + Phase D assignment/interview)*, `application_status_history` *(immutable audit log with `is_backward_move` flag)*, `hr_application_notes` *(internal HR-only)*, `notifications`, `notification_preferences`, `job_offers`, `offer_status_history`
