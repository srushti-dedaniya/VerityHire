"""Configurable email adapter supporting Resend HTTPS API and TLS SMTP.

Guarantees:
- Never logs API keys or SMTP passwords.
- Uses Resend HTTPS API when RESEND_API_KEY is configured.
- Otherwise uses TLS SMTP when SMTP_HOST and SMTP_FROM_EMAIL are configured.
- In local dev without either configured, appends messages to the gitignored
  file Backend/storage/temporary/dev_emails.log and reports status honestly.
"""

from datetime import datetime, timezone
from email.message import EmailMessage
import json
import logging
from pathlib import Path
import smtplib
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def build_mailto_url(to_email: str, subject: str, body: str) -> str:
    """Build a standard mailto: link for one-click sending via the recruiter's email client."""
    return f"mailto:{quote(to_email)}?subject={quote(subject)}&body={quote(body)}"


def _send_via_resend(api_key: str, from_email: str, to_email: str, subject: str, body_text: str) -> tuple[bool, str]:
    payload = json.dumps({
        "from": from_email,
        "to": [to_email],
        "subject": subject,
        "text": body_text,
    }).encode("utf-8")
    req = Request(
        "https://api.resend.com/emails",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "VerityHire/1.0",
        },
    )
    try:
        with urlopen(req, timeout=12) as resp:
            if 200 <= resp.status < 300:
                return True, f"Interview invitation email sent to {to_email} via Resend."
            return False, f"Resend returned status {resp.status}."
    except HTTPError as exc:
        try:
            err_body = json.loads(exc.read().decode("utf-8", errors="ignore"))
            msg = str(err_body.get("message") or f"HTTP {exc.code}")
        except Exception:
            msg = f"HTTP {exc.code}"
        logger.warning("Resend email delivery rejected (%s)", exc.code)
        return False, f"Resend rejected the email: {msg}"
    except URLError as exc:
        logger.warning("Resend connection failed: %s", type(exc.reason).__name__)
        return False, "Could not reach Resend email service."


def send_email(to_email: str, subject: str, body_text: str) -> dict[str, str]:
    """Send a plain-text email via Resend API, SMTP, or safe local dev log fallback."""
    settings = get_settings()
    recipient = to_email.strip()
    mailto_url = build_mailto_url(recipient, subject, body_text)

    if settings.resend_api_key.strip():
        ok, detail = _send_via_resend(
            api_key=settings.resend_api_key.strip(),
            from_email=(settings.resend_from_email or "onboarding@resend.dev").strip(),
            to_email=recipient,
            subject=subject,
            body_text=body_text,
        )
        return {
            "status": "sent" if ok else "failed",
            "provider": "resend",
            "detail": detail,
            "mailto_url": mailto_url,
        }

    if not settings.smtp_host or not settings.smtp_from_email:
        try:
            base_dir = Path(__file__).resolve().parents[2]
            log_dir = base_dir / settings.storage_root_dir / "temporary"
            log_dir.mkdir(parents=True, exist_ok=True)
            log_file = log_dir / "dev_emails.log"
            stamp = datetime.now(timezone.utc).isoformat()
            entry = (
                f"\n{'=' * 72}\n"
                f"TIMESTAMP: {stamp}\n"
                f"TO: {recipient}\n"
                f"SUBJECT: {subject}\n"
                f"{'-' * 72}\n"
                f"{body_text}\n"
            )
            with log_file.open("a", encoding="utf-8") as f:
                f.write(entry)
        except Exception as exc:
            logger.warning("Failed to write dev email log: %s", type(exc).__name__)
        return {
            "status": "logged_dev_no_smtp",
            "provider": "dev_log",
            "detail": (
                "Email saved to Backend/storage/temporary/dev_emails.log because no email "
                "provider is configured. Add RESEND_API_KEY or SMTP_* in Backend/.env to deliver "
                "real emails, or use 'Open in Email App'."
            ),
            "mailto_url": mailto_url,
        }

    msg = EmailMessage()
    msg["From"] = settings.smtp_from_email
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body_text)

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=12) as server:
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_username and settings.smtp_password:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(msg)
        return {
            "status": "sent",
            "provider": "smtp",
            "detail": f"Interview invitation email sent to {recipient}.",
            "mailto_url": mailto_url,
        }
    except Exception as exc:
        logger.warning("SMTP email delivery failed: %s", type(exc).__name__)
        return {
            "status": "failed",
            "provider": "smtp",
            "detail": "SMTP delivery failed. Check SMTP settings or use 'Open in Email App'.",
            "mailto_url": mailto_url,
        }
