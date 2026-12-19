"""Phase F security hardening, observability, config validation, and reliability tests."""

from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest

from app.core.cache import PublicCacheAdapter
from app.core.config import Settings
from app.core.logging import redact_sensitive_text
from app.core.rate_limit import SlidingWindowRateLimiter
from app.services.storage_service import S3StorageBackend, sanitize_display_filename, validate_document_bytes


def test_security_headers_and_request_id_propagation(client: TestClient) -> None:
    resp = client.get("/health/live", headers={"X-Request-ID": "trace-phase-f-123"})
    assert resp.status_code == 200
    assert resp.json() == {"status": "alive"}
    assert resp.headers["x-request-id"] == "trace-phase-f-123"
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert resp.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "camera=(self)" in resp.headers["permissions-policy"]
    assert "default-src 'none'" in resp.headers["content-security-policy"]

    # Auto-generated request ID when client does not send one
    resp2 = client.get("/health/live")
    assert len(resp2.headers["x-request-id"]) >= 16


def test_health_ready_and_no_secret_leakage(client: TestClient) -> None:
    h = client.get("/health")
    assert h.status_code == 200
    body = h.json()
    assert body["status"] == "ok"
    assert body["database"]["connected"] is True
    assert "providers" in body
    assert body["providers"]["rate_limit_backend"] in ("redis", "memory-single-node")
    # Ensure no raw secret values appear anywhere in health JSON
    raw_text = str(body).lower()
    for forbidden in ("secret_key", "api_key", "password", "turn_credential", "database_url"):
        assert forbidden not in raw_text

    ready = client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"

    # Simulated database outage marks /health/ready as 503 cleanly
    with patch("app.api.v1.endpoints.health.check_database_health", return_value={"type": "postgresql", "connected": False, "detail": "down"}):
        down = client.get("/health/ready")
        assert down.status_code == 503
        assert down.json()["status"] == "not_ready"


def test_log_redaction_scrubs_secrets_and_jwts() -> None:
    sample = (
        "Authorization: Bearer abcdef.123456.xyz "
        "password=SuperSecretValue123 "
        "token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    )
    scrubbed = redact_sensitive_text(sample)
    assert "SuperSecretValue123" not in scrubbed
    assert "abcdef.123456.xyz" not in scrubbed
    assert "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c" not in scrubbed
    assert "[REDACTED]" in scrubbed


def test_production_config_validation_rejects_insecure_defaults() -> None:
    insecure = Settings(
        environment="production",
        debug=True,
        cookie_secure=False,
        secret_key="short",
        database_url="",
        token_encryption_key="",
        cors_origins="*",
        storage_backend="s3",
        s3_bucket="",
    )
    issues = insecure.validate_production_settings()
    assert len(issues) >= 7
    assert any("SECRET_KEY" in i for i in issues)
    assert any("COOKIE_SECURE" in i for i in issues)
    assert any("S3_BUCKET" in i for i in issues)
    assert any("CORS_ORIGINS" in i for i in issues)

    secure = Settings(
        environment="production",
        debug=False,
        cookie_secure=True,
        secret_key="x" * 48,
        database_url="postgresql+psycopg2://u:p@db:5432/verityhire",
        token_encryption_key="MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=",
        cors_origins="https://app.verityhire.example",
        storage_backend="local",
    )
    assert secure.validate_production_settings() == []


def test_rate_limiter_enforces_429_and_retry_after() -> None:
    limiter = SlidingWindowRateLimiter()
    limiter.check("upload:1.2.3.4", max_requests=2, window_seconds=60)
    limiter.check("upload:1.2.3.4", max_requests=2, window_seconds=60)
    with pytest.raises(HTTPException) as exc_info:
        limiter.check("upload:1.2.3.4", max_requests=2, window_seconds=60)
    assert exc_info.value.status_code == 429
    assert "Retry-After" in (exc_info.value.headers or {})


def test_file_validation_and_path_traversal_protection() -> None:
    assert sanitize_display_filename("../../etc/passwd.pdf") == "passwd.pdf"
    assert ".." not in sanitize_display_filename("..\\..\\evil.docx")

    with pytest.raises(HTTPException) as empty_exc:
        validate_document_bytes(b"", "empty.pdf", "application/pdf")
    assert empty_exc.value.status_code == 400

    with pytest.raises(HTTPException) as exe_exc:
        validate_document_bytes(b"MZexecutable", "malware.exe", "application/octet-stream")
    assert exe_exc.value.status_code == 400

    with pytest.raises(HTTPException) as disguised_exc:
        validate_document_bytes(b"not really a pdf", "fake.pdf", "application/pdf")
    assert disguised_exc.value.status_code == 400


def test_public_cache_honest_fallback_and_s3_unconfigured_guard() -> None:
    cache = PublicCacheAdapter()
    health = cache.check_health()
    assert health["configured"] is False
    assert health["backend"] == "memory-single-node"
    cache.set_json("public:meta", {"version": "0.1.0"}, ttl_seconds=30)
    assert cache.get_json("public:meta") == {"version": "0.1.0"}

    with pytest.raises(HTTPException) as s3_exc:
        S3StorageBackend()
    assert s3_exc.value.status_code == 503


def test_oversized_request_body_rejected_early(client: TestClient) -> None:
    huge_len = str(20 * 1024 * 1024)
    resp = client.post("/api/v1/auth/login", headers={"Content-Length": huge_len}, content=b"{}")
    assert resp.status_code == 413
