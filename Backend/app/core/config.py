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

    # Authentication rate limiting
    rate_limit_enabled: bool = True
    auth_rate_limit_requests: int = 15
    auth_rate_limit_window_seconds: int = 60

    # Phase B: Resume Uploads, Storage & Batch Limits
    storage_backend: Literal["local", "s3"] = "local"
    storage_root_dir: str = "storage"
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


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
