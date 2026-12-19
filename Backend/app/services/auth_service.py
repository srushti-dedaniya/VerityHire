"""Authentication business logic: registration, login, refresh rotation, logout, reset."""

from datetime import timedelta
from pathlib import Path
from urllib.parse import quote
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.permissions import UserRole
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    password_needs_rehash,
    utc_now,
    verify_password,
)
from app.models.company import Company
from app.models.password_reset_token import PasswordResetToken
from app.models.recruiter_profile import RecruiterProfile
from app.models.refresh_token import RefreshToken
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.models.user_session import UserSession
from app.schemas.auth import HRRegisterRequest, StudentRegisterRequest
from app.services.audit_service import record_audit_event
from app.services.user_service import get_user_by_email

GENERIC_LOGIN_ERROR = "Invalid email or password."
GENERIC_RESET_MESSAGE = (
    "If an account exists for that email address, a password reset link has been prepared."
)
DEV_RESET_OUTBOX_FILE = (
    Path(__file__).resolve().parents[2] / "storage" / "temporary" / "dev_password_resets.log"
)


def _issue_session_and_tokens(
    db: Session,
    *,
    user: User,
    remember_me: bool,
    ip_address: str | None,
    user_agent: str | None,
) -> tuple[str, int, str, int]:
    """Create a session + refresh token pair and return (access, access_ttl, raw_refresh, max_age)."""
    settings = get_settings()
    now = utc_now()
    refresh_ttl = (
        timedelta(days=settings.refresh_token_remember_days)
        if remember_me
        else timedelta(hours=settings.refresh_token_expire_hours)
    )
    expires_at = now + refresh_ttl

    session = UserSession(
        user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent[:500] if user_agent else None,
        remember_me=remember_me,
        is_active=True,
        last_used_at=now,
        expires_at=expires_at,
    )
    db.add(session)
    db.flush()

    raw_refresh = generate_opaque_token(48)
    refresh_record = RefreshToken(
        user_id=user.id,
        session_id=session.id,
        token_hash=hash_opaque_token(raw_refresh),
        family_id=uuid.uuid4(),
        is_revoked=False,
        expires_at=expires_at,
    )
    db.add(refresh_record)

    access_token, access_expires_in = create_access_token(
        user_id=user.id,
        role=user.role.value,
        session_id=session.id,
    )
    return access_token, access_expires_in, raw_refresh, int(refresh_ttl.total_seconds())


def register_student(
    db: Session,
    payload: StudentRegisterRequest,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[User, str, int, str, int]:
    """Register a new Student user and profile, returning auth session tokens."""
    if get_user_by_email(db, payload.email) is not None:
        record_audit_event(
            db,
            event_type="auth.register.student",
            status="rejected_duplicate",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=UserRole.STUDENT,
        is_active=True,
        is_verified=False,
        last_login=utc_now(),
    )
    db.add(user)
    db.flush()

    profile = StudentProfile(
        user_id=user.id,
        university_name=payload.university_name.strip(),
        college_name=payload.college_name.strip() if payload.college_name else None,
        degree=payload.degree.strip(),
        department=payload.department.strip(),
        graduation_year=payload.graduation_year,
    )
    db.add(profile)

    access_token, access_ttl, raw_refresh, refresh_max_age = _issue_session_and_tokens(
        db,
        user=user,
        remember_me=False,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    record_audit_event(
        db,
        event_type="auth.register.student",
        user_id=user.id,
        resource="users",
        status="success",
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    db.refresh(user)
    return user, access_token, access_ttl, raw_refresh, refresh_max_age


def register_hr(
    db: Session,
    payload: HRRegisterRequest,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[User, str, int, str, int]:
    """Register a new HR / Recruiter user, company, and profile."""
    if get_user_by_email(db, payload.email) is not None:
        record_audit_event(
            db,
            event_type="auth.register.hr",
            status="rejected_duplicate",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    company = Company(
        name=payload.company_name.strip(),
        website=payload.company_website.strip() if payload.company_website else None,
        industry=payload.industry.strip(),
    )
    db.add(company)
    db.flush()

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=UserRole.HR,
        is_active=True,
        is_verified=False,
        last_login=utc_now(),
    )
    db.add(user)
    db.flush()

    profile = RecruiterProfile(
        user_id=user.id,
        company_id=company.id,
        company_name=payload.company_name.strip(),
        company_website=payload.company_website.strip() if payload.company_website else None,
        designation=payload.designation.strip(),
        industry=payload.industry.strip(),
    )
    db.add(profile)

    access_token, access_ttl, raw_refresh, refresh_max_age = _issue_session_and_tokens(
        db,
        user=user,
        remember_me=False,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    record_audit_event(
        db,
        event_type="auth.register.hr",
        user_id=user.id,
        resource="users",
        status="success",
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    db.refresh(user)
    return user, access_token, access_ttl, raw_refresh, refresh_max_age


def authenticate_user(
    db: Session,
    *,
    email: str,
    password: str,
    remember_me: bool,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[User, str, int, str, int]:
    """Authenticate credentials using generic error messages to avoid email enumeration."""
    user = get_user_by_email(db, email)
    if user is None or not user.is_active or not verify_password(password, user.hashed_password):
        record_audit_event(
            db,
            event_type="auth.login",
            user_id=user.id if user else None,
            status="failed",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=GENERIC_LOGIN_ERROR,
        )

    if password_needs_rehash(user.hashed_password):
        user.hashed_password = hash_password(password)

    user.last_login = utc_now()
    db.add(user)

    access_token, access_ttl, raw_refresh, refresh_max_age = _issue_session_and_tokens(
        db,
        user=user,
        remember_me=remember_me,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    record_audit_event(
        db,
        event_type="auth.login",
        user_id=user.id,
        status="success",
        ip_address=ip_address,
        user_agent=user_agent,
        details={"remember_me": remember_me},
    )
    db.commit()
    db.refresh(user)
    return user, access_token, access_ttl, raw_refresh, refresh_max_age


def _revoke_token_family_and_session(
    db: Session,
    *,
    family_id: uuid.UUID,
    session_id: uuid.UUID,
) -> None:
    now = utc_now()
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.is_revoked.is_(False))
        .values(is_revoked=True, revoked_at=now)
    )
    db.execute(
        update(UserSession)
        .where(UserSession.id == session_id, UserSession.is_active.is_(True))
        .values(is_active=False, revoked_at=now)
    )


def rotate_refresh_token(
    db: Session,
    raw_refresh_token: str | None,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[User, str, int, str, int]:
    """Validate and rotate a refresh token with reuse detection and session binding."""
    if not raw_refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing.",
        )

    token_hash = hash_opaque_token(raw_refresh_token)
    stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    stored = db.execute(stmt).scalar_one_or_none()
    if stored is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    now = utc_now()
    # Replay / reuse detection: revoke the entire family & session immediately
    if stored.is_revoked:
        _revoke_token_family_and_session(
            db,
            family_id=stored.family_id,
            session_id=stored.session_id,
        )
        record_audit_event(
            db,
            event_type="auth.refresh.reuse_detected",
            user_id=stored.user_id,
            status="revoked_family",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked. Please sign in again.",
        )

    session = db.get(UserSession, stored.session_id)
    user = db.get(User, stored.user_id)
    if (
        session is None
        or user is None
        or session.user_id != stored.user_id
        or not session.is_active
        or not user.is_active
        or stored.expires_at <= now
        or session.expires_at <= now
    ):
        _revoke_token_family_and_session(
            db,
            family_id=stored.family_id,
            session_id=stored.session_id,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please sign in again.",
        )

    # Rotate token within the same family & session
    settings = get_settings()
    ttl = (
        timedelta(days=settings.refresh_token_remember_days)
        if session.remember_me
        else timedelta(hours=settings.refresh_token_expire_hours)
    )
    new_raw_refresh = generate_opaque_token(48)
    new_expires_at = now + ttl
    new_record = RefreshToken(
        user_id=user.id,
        session_id=session.id,
        token_hash=hash_opaque_token(new_raw_refresh),
        family_id=stored.family_id,
        is_revoked=False,
        expires_at=new_expires_at,
    )
    db.add(new_record)
    db.flush()

    stored.is_revoked = True
    stored.revoked_at = now
    stored.replaced_by_id = new_record.id
    session.last_used_at = now
    session.expires_at = new_expires_at

    access_token, access_ttl = create_access_token(
        user_id=user.id,
        role=user.role.value,
        session_id=session.id,
    )
    db.commit()
    db.refresh(user)
    return user, access_token, access_ttl, new_raw_refresh, int(ttl.total_seconds())


def logout_with_refresh_token(
    db: Session,
    raw_refresh_token: str | None,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Revoke the active refresh token family and session on logout."""
    if not raw_refresh_token:
        return

    token_hash = hash_opaque_token(raw_refresh_token)
    stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    stored = db.execute(stmt).scalar_one_or_none()
    if stored is None:
        return

    _revoke_token_family_and_session(
        db,
        family_id=stored.family_id,
        session_id=stored.session_id,
    )
    record_audit_event(
        db,
        event_type="auth.logout",
        user_id=stored.user_id,
        status="success",
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()


def create_password_reset(
    db: Session,
    email: str,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> str:
    """Create a single-use hashed password reset token if the user exists.

    In local development only, writes the reset URL to a gitignored outbox file
    so developers can inspect it without exposing tokens in API responses or prod logs.
    """
    settings = get_settings()
    user = get_user_by_email(db, email)
    if user is None or not user.is_active:
        record_audit_event(
            db,
            event_type="auth.password_reset.request",
            status="ignored_unknown",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.commit()
        return GENERIC_RESET_MESSAGE

    raw_token = generate_opaque_token(32)
    expires_at = utc_now() + timedelta(minutes=settings.password_reset_expire_minutes)
    reset_entry = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_opaque_token(raw_token),
        expires_at=expires_at,
    )
    db.add(reset_entry)
    record_audit_event(
        db,
        event_type="auth.password_reset.request",
        user_id=user.id,
        status="success",
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()

    if settings.is_development:
        reset_link = f"{settings.frontend_url.rstrip('/')}/reset-password?token={quote(raw_token)}"
        DEV_RESET_OUTBOX_FILE.parent.mkdir(parents=True, exist_ok=True)
        with DEV_RESET_OUTBOX_FILE.open("a", encoding="utf-8") as fh:
            fh.write(f"[{utc_now().isoformat()}] {user.email} -> {reset_link}\n")

    return GENERIC_RESET_MESSAGE


def reset_password_with_token(
    db: Session,
    *,
    raw_token: str,
    new_password: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> str:
    """Reset a user's password and revoke all active sessions & refresh tokens."""
    token_hash = hash_opaque_token(raw_token)
    stmt = select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    reset_record = db.execute(stmt).scalar_one_or_none()

    now = utc_now()
    if reset_record is None or reset_record.used_at is not None or reset_record.expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )

    user = db.get(User, reset_record.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )

    user.hashed_password = hash_password(new_password)
    reset_record.used_at = now

    # Revoke all active refresh tokens & sessions for this user after password change
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.is_revoked.is_(False))
        .values(is_revoked=True, revoked_at=now)
    )
    db.execute(
        update(UserSession)
        .where(UserSession.user_id == user.id, UserSession.is_active.is_(True))
        .values(is_active=False, revoked_at=now)
    )
    record_audit_event(
        db,
        event_type="auth.password_reset.completed",
        user_id=user.id,
        status="success",
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    return "Password updated successfully. You can now sign in."
