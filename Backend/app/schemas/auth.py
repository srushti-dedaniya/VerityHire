"""Pydantic schemas for authentication, registration, and password reset."""

import re

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.schemas.recruiter import RecruiterProfileResponse
from app.schemas.student import StudentProfileResponse
from app.schemas.user import UserResponse


def validate_strong_password(password: str) -> str:
    """Require at least 8 chars with uppercase, lowercase, digit, and special char."""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must include at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must include at least one lowercase letter.")
    if not re.search(r"\d", password):
        raise ValueError("Password must include at least one digit.")
    if not re.search(r"[^A-Za-z0-9]", password):
        raise ValueError("Password must include at least one special character.")
    return password


class StudentRegisterRequest(BaseModel):
    """Payload for student account registration."""

    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)
    university_name: str = Field(min_length=2, max_length=250)
    college_name: str | None = Field(default=None, max_length=250)
    degree: str = Field(min_length=2, max_length=150)
    department: str = Field(min_length=2, max_length=150)
    graduation_year: int = Field(ge=1980, le=2040)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return validate_strong_password(value)

    @model_validator(mode="after")
    def passwords_match(self) -> "StudentRegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class HRRegisterRequest(BaseModel):
    """Payload for HR / Recruiter account registration."""

    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)
    company_name: str = Field(min_length=2, max_length=200)
    company_website: str | None = Field(default=None, max_length=500)
    designation: str = Field(min_length=2, max_length=150)
    industry: str = Field(min_length=2, max_length=150)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return validate_strong_password(value)

    @model_validator(mode="after")
    def passwords_match(self) -> "HRRegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class LoginRequest(BaseModel):
    """Login credentials payload."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    remember_me: bool = False

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class AuthTokenResponse(BaseModel):
    """Response carrying short-lived JWT access token and authenticated user summary."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class MeResponse(BaseModel):
    """Current authenticated user along with role-specific profile."""

    user: UserResponse
    student_profile: StudentProfileResponse | None = None
    recruiter_profile: RecruiterProfileResponse | None = None


class MessageResponse(BaseModel):
    """Generic status message response."""

    message: str


class ForgotPasswordRequest(BaseModel):
    """Password reset link request payload."""

    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class ResetPasswordRequest(BaseModel):
    """Password reset confirmation payload."""

    token: str = Field(min_length=16, max_length=512)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return validate_strong_password(value)

    @model_validator(mode="after")
    def passwords_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self
