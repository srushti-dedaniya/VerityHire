# VerityHire — Deployment

Future containerization, reverse-proxy, and environment deployment assets will live here:

- `frontend/` — Production Nginx/static build Dockerfile and config
- `backend/` — FastAPI production Dockerfile and entrypoint scripts
- `docker/` — Shared Docker Compose overrides, init scripts, and environment templates

> Note: Docker was not installed on the local development machine during initial inspection. Local development runs directly on Windows using Node.js, Python `.venv`, and PostgreSQL 17.5.
