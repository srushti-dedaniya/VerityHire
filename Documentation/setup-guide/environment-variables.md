# VerityHire — Environment Variables Reference

Copy `.env.example` to `.env` inside `Backend/` and `Frontend/`. Never commit `.env` files to Git.

## Backend (`Backend/.env`)

| Variable | Description | Default / Example |
| --- | --- | --- |
| `APP_NAME` | Service display name | `VerityHire API` |
| `APP_VERSION` | API semantic version | `0.1.0` |
| `ENVIRONMENT` | `development`, `staging`, or `production` (controls dev reset outbox) | `development` |
| `DEBUG` | Enable debug logging | `true` |
| `DATABASE_TYPE` | Active DB adapter (`postgresql` or `mongodb`) | `postgresql` |
| `DATABASE_URL` | SQLAlchemy PostgreSQL URL | `postgresql+psycopg2://<user>:<pass>@localhost:5432/verityhire` |
| `MONGODB_URL` | Optional MongoDB connection string | `mongodb://localhost:27017/verityhire` |
| `SECRET_KEY` | Random signing secret for JWTs (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) | *(required)* |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token TTL in minutes | `15` |
| `REFRESH_TOKEN_EXPIRE_HOURS` | Default refresh token TTL | `24` |
| `REFRESH_TOKEN_REMEMBER_DAYS` | Refresh token TTL when "Remember me" is checked | `30` |
| `PASSWORD_RESET_EXPIRE_MINUTES` | Reset link TTL | `30` |
| `REFRESH_COOKIE_NAME` | HttpOnly refresh cookie name | `verityhire_refresh_token` |
| `REFRESH_COOKIE_PATH` | Cookie path scope | `/api/v1/auth` |
| `COOKIE_SECURE` | Set `true` over HTTPS production | `false` (local dev) |
| `COOKIE_SAMESITE` | Cookie SameSite policy (`lax`, `strict`, `none`) | `lax` |
| `RATE_LIMIT_ENABLED` | Enable auth endpoint rate limiting | `true` |
| `AUTH_RATE_LIMIT_REQUESTS` | Max requests per window per IP+scope | `15` |
| `AUTH_RATE_LIMIT_WINDOW_SECONDS` | Rate limit window in seconds | `60` |
| `GEMINI_API_KEY` | Optional Gemini API key (future phases) | *(empty)* |
| `OPENAI_API_KEY` | Optional OpenAI API key (future phases) | *(empty)* |
| `GITHUB_TOKEN` | Optional GitHub token (future phases) | *(empty)* |
| `FRONTEND_URL` | Frontend base URL (used in reset links) | `http://localhost:5173` |
| `BACKEND_URL` | Backend base URL | `http://localhost:8000` |
| `CORS_ORIGINS` | Comma-separated allowed CORS origins | `http://localhost:5173,http://127.0.0.1:5173` |

## Frontend (`Frontend/.env`)

| Variable | Description | Default / Example |
| --- | --- | --- |
| `VITE_APP_NAME` | UI display title | `VerityHire` |
| `VITE_API_BASE_URL` | API v1 base URL (default `/api/v1` uses Vite dev proxy so localhost cookies match) | `/api/v1` |
