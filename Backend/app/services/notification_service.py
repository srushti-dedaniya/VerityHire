"""Database-backed in-app notification service (no external email required)."""

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.notification import Notification


def create_notification(
    db: Session,
    *,
    user_id: UUID,
    event_type: str,
    title: str,
    message: str,
    action_url: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> Notification:
    """Create a private in-app notification inside the active DB transaction."""
    item = Notification(
        user_id=user_id,
        event_type=event_type,
        title=title[:200],
        message=message[:1000],
        action_url=action_url[:400] if action_url else None,
        metadata_json=metadata or {},
    )
    db.add(item)
    return item
