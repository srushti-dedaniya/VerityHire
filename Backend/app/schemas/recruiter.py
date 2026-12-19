"""Pydantic schemas for HR / Recruiter profile retrieval and updates."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RecruiterProfileResponse(BaseModel):
    """Recruiter profile payload returned to the owning HR user."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    company_id: UUID | None = None
    company_name: str
    company_website: str | None = None
    company_description: str | None = None
    company_size: str | None = None
    industry: str | None = None
    designation: str | None = None
    department: str | None = None
    location: str | None = None
    phone_number: str | None = None
    linkedin_url: str | None = None
    created_at: datetime
    updated_at: datetime


class RecruiterProfileUpdateRequest(BaseModel):
    """Editable fields on a recruiter's own profile."""

    company_name: str | None = Field(default=None, min_length=2, max_length=200)
    company_website: str | None = Field(default=None, max_length=500)
    company_description: str | None = Field(default=None, max_length=3000)
    company_size: str | None = Field(default=None, max_length=100)
    industry: str | None = Field(default=None, max_length=150)
    designation: str | None = Field(default=None, max_length=150)
    department: str | None = Field(default=None, max_length=150)
    location: str | None = Field(default=None, max_length=200)
    phone_number: str | None = Field(default=None, max_length=30)
    linkedin_url: str | None = Field(default=None, max_length=500)
