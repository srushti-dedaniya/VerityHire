"""Pydantic schemas for Student profile retrieval and updates."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


def _validate_optional_url(value: HttpUrl | str | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


class StudentProfileResponse(BaseModel):
    """Student profile payload returned to the owning student."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    university_name: str | None = None
    college_name: str | None = None
    degree: str | None = None
    department: str | None = None
    graduation_year: int | None = None
    current_year: int | None = None
    semester: int | None = None
    location: str | None = None
    phone_number: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None
    portfolio_url: str | None = None
    bio: str | None = None
    created_at: datetime
    updated_at: datetime


class StudentProfileUpdateRequest(BaseModel):
    """Editable fields on a student's own profile."""

    university_name: str | None = Field(default=None, max_length=250)
    college_name: str | None = Field(default=None, max_length=250)
    degree: str | None = Field(default=None, max_length=150)
    department: str | None = Field(default=None, max_length=150)
    graduation_year: int | None = Field(default=None, ge=1980, le=2040)
    current_year: int | None = Field(default=None, ge=1, le=8)
    semester: int | None = Field(default=None, ge=1, le=16)
    location: str | None = Field(default=None, max_length=200)
    phone_number: str | None = Field(default=None, max_length=30)
    linkedin_url: str | None = Field(default=None, max_length=500)
    github_url: str | None = Field(default=None, max_length=500)
    portfolio_url: str | None = Field(default=None, max_length=500)
    bio: str | None = Field(default=None, max_length=2000)
