"""Application-managed symmetric encryption (Fernet) for external tokens at rest."""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


def _get_fernet() -> Fernet:
    settings = get_settings()
    key = settings.token_encryption_key.strip()
    if key:
        return Fernet(key.encode("utf-8"))
    # Fallback derivation strictly from SECRET_KEY when dedicated key isn't set in dev
    if not settings.secret_key:
        raise RuntimeError(
            "TOKEN_ENCRYPTION_KEY (or SECRET_KEY) must be configured to encrypt external tokens."
        )
    digest = hashlib.sha256(f"verityhire-token-enc:{settings.secret_key}".encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a sensitive token string before storing in PostgreSQL."""
    if not plaintext:
        raise ValueError("Cannot encrypt empty secret.")
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt a stored Fernet ciphertext back into plaintext."""
    try:
        return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Stored token could not be decrypted with the current key.") from exc
