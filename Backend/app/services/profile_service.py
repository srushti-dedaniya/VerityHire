"""Profile services for Student and HR / Recruiter self-management."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.recruiter_profile import RecruiterProfile
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.schemas.recruiter import RecruiterProfileUpdateRequest
from app.schemas.student import StudentProfileUpdateRequest


def get_or_create_student_profile(db: Session, user: User) -> StudentProfile:
    """Fetch the owning student's profile, creating an empty row if absent."""
    stmt = select(StudentProfile).where(StudentProfile.user_id == user.id)
    profile = db.execute(stmt).scalar_one_or_none()
    if profile is None:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def update_student_profile(
    db: Session,
    user: User,
    payload: StudentProfileUpdateRequest,
) -> StudentProfile:
    """Update the authenticated student's own profile fields."""
    profile = get_or_create_student_profile(db, user)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip() or None
        setattr(profile, field, value)

    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def get_or_create_recruiter_profile(db: Session, user: User) -> RecruiterProfile:
    """Fetch the owning HR user's recruiter profile."""
    stmt = select(RecruiterProfile).where(RecruiterProfile.user_id == user.id)
    profile = db.execute(stmt).scalar_one_or_none()
    if profile is None:
        profile = RecruiterProfile(user_id=user.id, company_name="Unassigned Company")
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def update_recruiter_profile(
    db: Session,
    user: User,
    payload: RecruiterProfileUpdateRequest,
) -> RecruiterProfile:
    """Update the authenticated HR user's recruiter profile and linked company summary."""
    profile = get_or_create_recruiter_profile(db, user)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if isinstance(value, str):
            stripped = value.strip()
            value = stripped or None if field != "company_name" else (stripped or profile.company_name)
        setattr(profile, field, value)

    if profile.company_id is not None:
        company = db.get(Company, profile.company_id)
        if company is not None:
            if "company_name" in updates and profile.company_name:
                company.name = profile.company_name
            if "company_website" in updates:
                company.website = profile.company_website
            if "company_description" in updates:
                company.description = profile.company_description
            if "company_size" in updates:
                company.company_size = profile.company_size
            if "industry" in updates:
                company.industry = profile.industry
            if "location" in updates:
                company.location = profile.location
            db.add(company)

    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile
