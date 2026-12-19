# VerityHire — System Architecture

## Overview

VerityHire is a modular dual-portal platform backed by a single FastAPI service and a PostgreSQL database:

```text
+-----------------------+       +-----------------------+
|    Student Portal     |       |       HR Portal       |
|  (React + TS + Vite)  |       |  (React + TS + Vite)  |
+-----------+-----------+       +-----------+-----------+
            |                               |
            +---------------+---------------+
                            | REST / JSON (Axios)
                            v
          +------------------------------------+
          |       FastAPI Backend (/api/v1)    |
          |  auth | student | recruiter | jobs |
          |  resumes | matching | evidence     |
          |  assessments | coding | interviews |
          +---------+----------------+---------+
                    |                |
        +-----------+---+      +-----+----------------+
        | Database Layer|      | Modular AI & Engines |
        | factory/repos |      | resume_parser        |
        | PostgreSQL 17 |      | matching_engine      |
        | (SQLAlchemy + |      | evidence_verification|
        |  Alembic)     |      | coding_engine        |
        +---------------+      | interview_engine     |
                               +----------------------+
```

## Architectural Boundaries

1. **Presentation (`Frontend/`)**: Role-specific layouts (`PublicLayout`, `AuthLayout`, `StudentLayout`, `HRLayout`), route guards (`ProtectedRoute`, `RoleBasedRoute`), typed Axios client (`src/services/api/client.ts`).
2. **API Layer (`Backend/app/api/v1/`)**: Thin FastAPI routers validating input/output via Pydantic schemas and delegating to services.
3. **Domain Engines (`Backend/app/*_engine/`, `Backend/app/ai_engine/`)**: Isolated modules for parsing, matching, GitHub/project verification, sandboxed coding evaluation, and interview analysis.
4. **Persistence (`Backend/app/database/`)**: Database engine selection isolated in `database_factory.py`; PostgreSQL session/ORM base in `connections/postgres.py`; reserved MongoDB adapter in `connections/mongodb.py`; repository modules in `repositories/`.
5. **Private Storage (`Backend/storage/`)**: Resumes, temporary files, and generated reports remain private on disk (or future encrypted object storage) and are ignored by Git.
6. **ML R&D Workspace (`AI-Models/`)**: Kept strictly outside `Backend/app/` so experimentation and datasets never bloat runtime deployments.
