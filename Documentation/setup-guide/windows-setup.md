# VerityHire — Windows Setup Guide

## Verified Local Environment

| Tool | Inspected Version |
| --- | --- |
| OS | Microsoft Windows 10 Pro (Build 19045, 64-bit) |
| Node.js | `v26.3.1` |
| npm | `11.16.0` |
| Python | `3.10.6` (`venv` and `pip` available) |
| Git | `2.55.0.windows.3` |
| PostgreSQL | `17.5` (`postgresql-x64-17`, Running on `localhost:5432`) |
| MongoDB | `8.2` (`MongoDB`, Running on `localhost:27017` — not selected) |
| Docker | Not installed (optional) |

## Starting the Project Locally (PowerShell)

### 1. Verify PostgreSQL Service

```powershell
Get-Service postgresql-x64-17
pg_isready -h localhost -p 5432
```

If creating the database manually on a fresh machine:

```powershell
psql -h localhost -p 5432 -U postgres -c "CREATE DATABASE verityhire;"
```

### 2. Start Backend

```powershell
cd c:\Users\admin\OneDrive\Desktop\VerityHire\Backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Verify: open `http://127.0.0.1:8000/api/v1/health`.

### 3. Start Frontend

In a second PowerShell window:

```powershell
cd c:\Users\admin\OneDrive\Desktop\VerityHire\Frontend
npm run dev
```

Verify: open `http://localhost:5173`.

## Security Reminder

The local PostgreSQL 17.5 installation currently allows passwordless local host trust authentication. Before deploying or exposing the database beyond localhost, configure a dedicated least-privilege PostgreSQL user with a strong password and update `Backend/.env`.
