"""Cryptographic utilities: Argon2id password hashing, JWTs, and opaque tokens."""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Any
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
import jwt
from jwt.exceptions import InvalidTokenError

from app.core.config import get_settings

_password_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,
    parallelism=2,
)


def utc_now() -> datetime:
    """Return timezone-aware current UTC datetime."""
    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    try:
        return _password_hasher.verify(hashed_password, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def password_needs_rehash(hashed_password: str) -> bool:
    """Check whether an existing Argon2id hash should be upgraded."""
    try:
        return _password_hasher.check_needs_rehash(hashed_password)
    except (InvalidHashError, VerificationError):
        return False


def generate_opaque_token(nbytes: int = 48) -> str:
    """Generate a cryptographically strong URL-safe opaque token."""
    return secrets.token_urlsafe(nbytes)


def hash_opaque_token(raw_token: str) -> str:
    """Return hex SHA-256 digest of a raw opaque token for database storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _require_secret_key() -> str:
    settings = get_settings()
    if not settings.secret_key or settings.secret_key.startswith("change-me"):
        raise RuntimeError(
            "SECRET_KEY is not securely configured. Set a strong random value in Backend/.env."
        )
    return settings.secret_key


def create_access_token(
    *,
    user_id: UUID,
    role: str,
    session_id: UUID,
    expires_minutes: int | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token and return (token, expires_in_seconds)."""
    settings = get_settings()
    ttl_minutes = expires_minutes or settings.access_token_expire_minutes
    now = utc_now()
    expires_at = now + timedelta(minutes=ttl_minutes)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "sid": str(session_id),
        "type": "access",
        "jti": secrets.token_hex(16),
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, _require_secret_key(), algorithm=settings.jwt_algorithm)
    return token, ttl_minutes * 60


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token. Raises ValueError on failure."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            _require_secret_key(),
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "role", "sid", "type", "exp", "iat"]},
        )
    except InvalidTokenError as exc:
        raise ValueError("Invalid or expired access token") from exc

    if payload.get("type") != "access":
        raise ValueError("Invalid token type")
    return payload
