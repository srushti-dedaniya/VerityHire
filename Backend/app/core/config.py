"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings schema for VerityHire Backend."""

    app_name: str = "VerityHire API"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = True

    # Database selection & URLs
    database_type: Literal["postgresql", "mongodb"] = "postgresql"
    database_url: str = ""
    mongodb_url: str = ""

    # Security & JWT configuration (loaded strictly from environment)
    secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_hours: int = 24
    refresh_token_remember_days: int = 30
    password_reset_expire_minutes: int = 30

    # Cookie settings for refresh tokens
    refresh_cookie_name: str = "verityhire_refresh_token"
    refresh_cookie_path: str = "/api/v1/auth"
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_domain: str | None = None

    # Authentication & sensitive-endpoint rate limiting
    rate_limit_enabled: bool = True
    auth_rate_limit_requests: int = 15
    auth_rate_limit_window_seconds: int = 60
    upload_rate_limit_requests: int = 30
    upload_rate_limit_window_seconds: int = 60
    ai_rate_limit_requests: int = 20
    ai_rate_limit_window_seconds: int = 60
    application_rate_limit_requests: int = 25
    application_rate_limit_window_seconds: int = 60

    # Database connection pool tuning (PostgreSQL)
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout_seconds: int = 30
    db_pool_recycle_seconds: int = 1800
    db_connect_timeout_seconds: int = 10

    # Optional Redis (distributed rate limiting & public read caching)
    redis_url: str = ""

    # Phase F: Observability & Security Headers
    log_json: bool = False
    enable_hsts: bool = False
    max_request_body_mb: int = 15

    # Phase B: Resume Uploads, Storage & Batch Limits
    storage_backend: Literal["local", "s3"] = "local"
    storage_root_dir: str = "storage"
    s3_bucket: str = ""
    s3_region: str = ""
    s3_endpoint_url: str = ""
    s3_signed_url_expire_seconds: int = 300
    max_resume_size_mb: int = 10
    max_batch_resumes: int = 50
    resume_retention_days: int = 90

    # Phase B: AI Matching & Scoring Weights (normalized if category N/A)
    embedding_provider: Literal["tfidf", "sentence-transformers"] = "tfidf"
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    score_weight_skills: float = 0.35
    score_weight_experience: float = 0.20
    score_weight_projects: float = 0.20
    score_weight_education: float = 0.10
    score_weight_semantic: float = 0.10
    score_weight_completeness: float = 0.05

    # Phase C: GitHub OAuth, Token Encryption & Safe External Verification
    token_encryption_key: str = ""
    github_client_id: str = ""
    github_client_secret: str = ""
    github_redirect_uri: str = "http://localhost:8000/api/v1/github/callback"
    github_api_base_url: str = "https://api.github.com"
    url_verify_timeout_seconds: int = 8
    url_verify_max_bytes: int = 512000
    max_certificate_size_mb: int = 5

    # Phase D: Sandboxed Code Execution (Judge0), WebRTC, Recording & Transcription
    judge0_api_url: str = ""
    judge0_api_key: str = ""
    judge0_timeout_seconds: int = 12
    code_exec_cpu_limit_sec: float = 2.0
    code_exec_memory_limit_kb: int = 128000
    webrtc_stun_urls: str = "stun:stun.l.google.com:19302"
    webrtc_turn_url: str = ""
    webrtc_turn_username: str = ""
    webrtc_turn_credential: str = ""
    recording_retention_days: int = 30
    transcription_provider: Literal["none", "whisper_local", "external_api"] = "none"

    # Optional Resend API or SMTP email delivery (falls back safely to dev_emails.log)
    resend_api_key: str = ""
    resend_from_email: str = "onboarding@resend.dev"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_use_tls: bool = True

    # External AI / Platform Keys (placeholders only; supplied via .env)
    gemini_api_key: str = ""
    openai_api_key: str = ""
    github_token: str = ""

    # URLs & CORS
    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_development(self) -> bool:
        """Return True when running in local development environment."""
        return self.environment.lower() == "development"

    @property
    def is_production(self) -> bool:
        """Return True when running in production environment."""
        return self.environment.lower() == "production"

    def validate_production_settings(self) -> list[str]:
        """Return configuration error strings when insecure defaults exist in production."""
        issues: list[str] = []
        if not self.is_production:
            return issues
        if not self.secret_key or len(self.secret_key) < 32 or self.secret_key.startswith("change-me"):
            issues.append("SECRET_KEY must be set to a random value of at least 32 characters in production.")
        if not self.database_url:
            issues.append("DATABASE_URL must be configured in production.")
        if self.debug:
            issues.append("DEBUG must be false in production.")
        if not self.cookie_secure:
            issues.append("COOKIE_SECURE must be true in production (HTTPS).")
        if not self.token_encryption_key or self.token_encryption_key.startswith("change-me"):
            issues.append("TOKEN_ENCRYPTION_KEY must be set in production for encrypted tokens/test cases.")
        if self.storage_backend == "s3" and not self.s3_bucket:
            issues.append("S3_BUCKET must be configured when STORAGE_BACKEND=s3.")
        if any("*" in origin for origin in self.cors_origin_list):
            issues.append("CORS_ORIGINS must not contain wildcard '*' in production.")
        return issues

    def provider_status(self) -> dict[str, object]:
        """Return non-secret boolean configuration/availability flags for monitoring."""
        return {
            "storage_backend": self.storage_backend,
            "s3_configured": bool(self.s3_bucket),
            "redis_configured": bool(self.redis_url),
            "judge0_configured": bool(self.judge0_api_url),
            "github_oauth_configured": bool(self.github_client_id and self.github_client_secret),
            "turn_configured": bool(self.webrtc_turn_url and self.webrtc_turn_username),
            "transcription_provider": self.transcription_provider,
            "embedding_provider": self.embedding_provider,
            "ai_key_configured": bool(self.gemini_api_key or self.openai_api_key),
            "smtp_configured": bool(self.smtp_host and self.smtp_from_email),
            "resend_configured": bool(self.resend_api_key),
            "rate_limit_backend": "redis" if self.redis_url else "memory-single-node",
        }


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
