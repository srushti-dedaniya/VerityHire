# VerityHire — Backend (FastAPI)

Modular FastAPI backend powering both the **Student Portal** and **HR Portal** of VerityHire.

## Database Selection

- **Selected Database:** PostgreSQL 17.5 (isolated under `app/database/connections/postgres.py`)
- **ORM:** SQLAlchemy 2.x
- **Migrations:** Alembic (`alembic.ini`, `app/database/migrations/`)
- **Optional Adapter:** MongoDB stub isolated under `app/database/connections/mongodb.py`

All database-specific logic is routed through `app/database/database_factory.py` and future repositories in `app/database/repositories/`.

## Local Setup (Windows PowerShell)

```powershell
cd Backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your local DATABASE_URL
```

## Run the Server

```powershell
cd Backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Health check: `http://127.0.0.1:8000/api/v1/health`
- OpenAPI docs: `http://127.0.0.1:8000/docs`

## Run Tests

```powershell
cd Backend
.\.venv\Scripts\Activate.ps1
pytest
```

## Storage Privacy Notice

Files inside `storage/resumes/`, `storage/temporary/`, and `storage/reports/` are **never** served publicly and are ignored by Git.
