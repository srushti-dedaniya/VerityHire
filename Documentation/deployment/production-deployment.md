# VerityHire — Production Deployment Guide

This guide documents how to deploy **VerityHire** safely once hosting accounts and external credentials are provisioned. No cloud resources have been created or deployed automatically.

## 1. Architecture Components

- **Frontend:** Static Vite production build served over HTTPS via Nginx (or Vercel / Cloudflare Pages / S3+CloudFront) with SPA fallback (`try_files $uri /index.html`).
- **Backend:** FastAPI served with Uvicorn/Gunicorn behind an HTTPS reverse proxy (`X-Forwarded-Proto: https`).
- **Database:** Managed PostgreSQL 17 with TLS enabled and automated daily backups.
- **Optional Redis:** Recommended for multi-replica deployments so rate limiting (`REDIS_URL`) and public caching are shared across backend workers.
- **Optional Object Storage:** Private S3-compatible bucket (`STORAGE_BACKEND=s3`) using short-lived pre-signed URLs (`boto3`).

## 2. Required Production Environment Variables (Backend)

`app/core/config.py` validates these at startup when `ENVIRONMENT=production` and **refuses to start** if insecure defaults remain:

- `ENVIRONMENT=production`
- `DEBUG=false`
- `COOKIE_SECURE=true`
- `LOG_JSON=true`
- `ENABLE_HSTS=true`
- `DATABASE_URL=postgresql+psycopg2://<user>:<pass>@<host>:5432/<db>?sslmode=require`
- `SECRET_KEY=<>=32 random chars>`
- `TOKEN_ENCRYPTION_KEY=<Fernet key>`
- `CORS_ORIGINS=https://app.yourdomain.com` (no `*` wildcard)

### Optional External Provider Keys
- `REDIS_URL=rediss://...` (distributed rate limiting & public cache)
- `STORAGE_BACKEND=s3`, `S3_BUCKET`, `S3_REGION`, `S3_ENDPOINT_URL`
- `JUDGE0_API_URL`, `JUDGE0_API_KEY` (sandboxed code execution)
- `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `GITHUB_REDIRECT_URI`
- `WEBRTC_TURN_URL`, `WEBRTC_TURN_USERNAME`, `WEBRTC_TURN_CREDENTIAL`
- `GEMINI_API_KEY` / `OPENAI_API_KEY` / `TRANSCRIPTION_PROVIDER`

## 3. Operational Probes

| Endpoint | Purpose |
| --- | --- |
| `GET /health/live` | Liveness probe (process alive) |
| `GET /health/ready` | Readiness probe (`200` if DB reachable, `503` otherwise) |
| `GET /health` | Full diagnostic status (DB, optional Redis, non-secret provider flags) |

Non-essential providers (Judge0, Redis, GitHub OAuth, AI keys) never cause `/health/ready` to fail.

## 4. Database Migrations

Always run migrations as an explicit release step before rolling new backend containers:

```bash
cd Backend
alembic upgrade head
```

## 5. Docker Compose Note

When building the frontend container with `Deployment/frontend/nginx.conf`, copy `Deployment/frontend/nginx.conf` into `Frontend/nginx.conf` or set the build context to repo root in your orchestrator. Locally, run:

```powershell
# With optional Redis enabled
docker compose --profile redis up --build
```
