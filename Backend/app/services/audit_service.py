"""Audit log helper for security and auth event recording."""

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def record_audit_event(
    db: Session,
    *,
    event_type: str,
    user_id: UUID | None = None,
    resource: str | None = None,
    status: str = "success",
    ip_address: str | None = None,
    user_agent: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Persist an immutable audit log entry inside the current DB session."""
    entry = AuditLog(
        user_id=user_id,
        event_type=event_type,
        resource=resource,
        status=status,
        ip_address=ip_address,
        user_agent=user_agent[:500] if user_agent else None,
        details=details,
    )
    db.add(entry)
    return entry
