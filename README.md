# VerityHire

**AI-Powered Career Readiness & Recruitment Intelligence Platform**

VerityHire unifies two role-specific portals on a shared FastAPI backend, PostgreSQL 17.5 database, and modular AI intelligence architecture:

1. **Student Portal** (`/student/dashboard`) — Career readiness workspace for resume analysis, JD matching, project verification, assessments, and applications.
2. **HR Portal** (`/hr/dashboard`) — Structured recruitment workspace for company profiles, jobs, batch screening, candidate comparison, and interviews.

> **Project Status:** **Phase G Complete** — Full end-to-end platform across Phases A–G: Auth & RBAC, Resume Intelligence & Batch Screening, Skill Gaps / GitHub / Evidence / Roadmaps, Coding Assessments & WebRTC Interviews, Recruitment Pipeline / Kanban / Analytics / Offers, Production Security & CI/CD, plus AI Job Description Generator, Explainable Recruitment Platform Recommender, and Multi-Platform Assisted Publishing Center.

---

## Design System

- **Palette:** Warm Ivory `#F2E9DC`, Soft Beige `#E5D5C1`, Terracotta `#A95635`, Deep Teal `#174D49`, Espresso `#29251F`, Warm White `#FFFCF8`
- **Typography:** Playfair Display (main headings), DM Serif Display (secondary headings), DM Sans (body), Caveat (sparingly as decorative accents)

---

## Authentication & RBAC Overview

- **Register as Student:** Open `/register`, choose **Join as a Student**, complete `/register/student` (creates `users` + `student_profiles`).
- **Register as HR:** Open `/register`, choose **Join as an HR / Recruiter**, complete `/register/hr` (creates `users` + `companies` + `recruiter_profiles`).
- **Token Strategy:** Short-lived JWT access tokens (`15m`) kept **in memory**; opaque SHA-256-hashed refresh tokens rotated inside **HttpOnly, SameSite=Lax** cookies (`/api/v1/auth`). Replay of a revoked token invalidates the whole token family & session.
- **Role-Based Permissions:** Enforced server-side via `get_current_user`, `require_student`, and `require_hr` FastAPI dependencies, plus frontend `ProtectedRoute` and `RoleBasedRoute`.
- **Password Reset (local dev):** `POST /api/v1/auth/forgot-password` returns a generic message and, only when `ENVIRONMENT=development`, appends reset links to the gitignored file `Backend/storage/temporary/dev_password_resets.log`.

See full docs:
- [Database Schema](Documentation/database-schema/database-design.md)
- [API Overview](Documentation/api-documentation/api-overview.md)
- [Environment Variables](Documentation/setup-guide/environment-variables.md)
- [Production Deployment Guide](Documentation/deployment/production-deployment.md)
- [PostgreSQL Backup & Recovery](Documentation/deployment/backup-and-recovery.md)
- [Windows Setup Guide](Documentation/setup-guide/windows-setup.md)

---

## Quick Start (Windows PowerShell)

### 1. Apply Database Migrations

```powershell
cd Backend
.\.venv\Scripts\Activate.ps1
alembic upgrade head
```

### 2. Start Backend (FastAPI)

```powershell
cd Backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host localhost --port 8000
```

Health check: `http://localhost:8000/api/v1/health` · OpenAPI docs: `http://localhost:8000/docs`

### 3. Start Frontend (React + Vite)

```powershell
cd Frontend
npm run dev
```

App URL: `http://localhost:5173` (Vite proxies `/api` to `http://localhost:8000` so cookies share origin cleanly.)

### 4. Run Tests

```powershell
# Backend (uses isolated verityhire_test PostgreSQL database)
cd Backend
.\.venv\Scripts\Activate.ps1
pytest -v

# Frontend (Vitest + React Testing Library)
cd Frontend
npm test
npm run typecheck
npm run build
```

---

## Development Roadmap

- ✅ **Foundation** — Environment inspection, PostgreSQL 17.5 selection, modular folder scaffold
- ✅ **Phase A** — PostgreSQL schema & Alembic migration, Student/HR auth, RBAC, editorial UI & dashboard shells, backend + frontend tests
- ✅ **Phase B** — Secure PDF/DOCX parsing, JD intelligence, hybrid TF-IDF semantic matcher, explainable evidence scoring, PDF/CSV reports, Student & HR workflows
- ✅ **Phase C** — Skill Gap Intelligence, GitHub OAuth/repo analyzer, SSRF-safe project URL & certificate evidence, Personalized Learning Roadmaps, consent-scoped HR evidence
- ✅ **Phase D** — Coding Assessment Builder, Judge0 sandbox adapter, encrypted hidden tests, consent monitoring, Interview Scheduling, WebRTC video rooms, content-only AI interview evaluation, unified reports
- ✅ **Phase E** — Job Posting Management, Student Job Discovery & Saved Jobs, Transactional Applications, 10-Stage Audited Kanban Pipeline, Phase D Integration, In-App Notifications, Hiring Analytics, Offer Management
- ✅ **Phase F** — Security Hardening, Redacting Structured Logging, Request Tracing, Health Probes, DB Pool Tuning, Optional Redis/S3 Adapters, Frontend Code Splitting, GitHub Actions CI, Docker/Nginx Configs, Backup Docs & Accessibility
- ✅ **Phase G** — AI Job Description Generator, Requirement & Screening Question Intelligence, Explainable Recruitment Platform Recommender, Encrypted OAuth Adapter, Multi-Platform Assisted Publishing Center & External Posting Tracker
