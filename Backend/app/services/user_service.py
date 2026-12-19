"""User service handling account lookups and self-service updates."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.user import UserUpdateRequest


def get_user_by_email(db: Session, email: str) -> User | None:
    """Find a user by normalized lowercase email."""
    stmt = select(User).where(User.email == email.strip().lower())
    return db.execute(stmt).scalar_one_or_none()


def update_current_user(db: Session, user: User, payload: UserUpdateRequest) -> User:
    """Update editable fields on the authenticated user's own account."""
    updates = payload.model_dump(exclude_unset=True)
    if "full_name" in updates and updates["full_name"] is not None:
        user.full_name = updates["full_name"].strip()
    if "profile_image" in updates:
        value = updates["profile_image"]
        user.profile_image = value.strip() if isinstance(value, str) and value.strip() else None

    db.add(user)
    db.commit()
    db.refresh(user)
    return user
