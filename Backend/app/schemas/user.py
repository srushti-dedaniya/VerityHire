"""Pydantic schemas for User responses and self-profile updates."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.permissions import UserRole


class UserResponse(BaseModel):
    """Publicly safe representation of a User (never exposes hashed_password)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    is_verified: bool
    profile_image: str | None = None
    created_at: datetime
    updated_at: datetime
    last_login: datetime | None = None


class UserUpdateRequest(BaseModel):
    """Editable basic account fields for the authenticated user."""

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    profile_image: str | None = Field(default=None, max_length=500)
