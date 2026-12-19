"""Authentication endpoints: register, login, refresh, logout, me, password reset."""

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import get_current_user
from app.core.permissions import UserRole
from app.core.rate_limit import get_client_ip, rate_limit_auth
from app.database.connections.postgres import get_db_session
from app.models.user import User
from app.schemas.auth import (
    AuthTokenResponse,
    ForgotPasswordRequest,
    HRRegisterRequest,
    LoginRequest,
    MeResponse,
    MessageResponse,
    ResetPasswordRequest,
    StudentRegisterRequest,
)
from app.schemas.recruiter import RecruiterProfileResponse
from app.schemas.student import StudentProfileResponse
from app.schemas.user import UserResponse
from app.services import auth_service, profile_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_refresh_cookie(response: Response, raw_token: str, max_age: int) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=raw_token,
        max_age=max_age,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path=settings.refresh_cookie_path,
        domain=settings.cookie_domain or None,
    )


def _clear_refresh_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path=settings.refresh_cookie_path,
        domain=settings.cookie_domain or None,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
    )


@router.post(
    "/register/student",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_auth("register_student"))],
    summary="Register a new Student account",
)
def register_student(
    payload: StudentRegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db_session),
) -> AuthTokenResponse:
    user, access_token, expires_in, raw_refresh, max_age = auth_service.register_student(
        db,
        payload,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _set_refresh_cookie(response, raw_refresh, max_age)
    return AuthTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/register/hr",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_auth("register_hr"))],
    summary="Register a new HR / Recruiter account",
)
def register_hr(
    payload: HRRegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db_session),
) -> AuthTokenResponse:
    user, access_token, expires_in, raw_refresh, max_age = auth_service.register_hr(
        db,
        payload,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _set_refresh_cookie(response, raw_refresh, max_age)
    return AuthTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/login",
    response_model=AuthTokenResponse,
    dependencies=[Depends(rate_limit_auth("login"))],
    summary="Authenticate Student or HR user",
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db_session),
) -> AuthTokenResponse:
    user, access_token, expires_in, raw_refresh, max_age = auth_service.authenticate_user(
        db,
        email=payload.email,
        password=payload.password,
        remember_me=payload.remember_me,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _set_refresh_cookie(response, raw_refresh, max_age)
    return AuthTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
    dependencies=[Depends(rate_limit_auth("refresh"))],
    summary="Rotate refresh token cookie and issue new access token",
)
def refresh_tokens(
    request: Request,
    response: Response,
    db: Session = Depends(get_db_session),
) -> AuthTokenResponse:
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    try:
        user, access_token, expires_in, new_raw_refresh, max_age = auth_service.rotate_refresh_token(
            db,
            raw_refresh,
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    except Exception:
        _clear_refresh_cookie(response)
        raise

    _set_refresh_cookie(response, new_raw_refresh, max_age)
    return AuthTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Revoke current session and clear refresh token cookie",
)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db_session),
) -> MessageResponse:
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    auth_service.logout_with_refresh_token(
        db,
        raw_refresh,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _clear_refresh_cookie(response)
    return MessageResponse(message="Signed out successfully.")


@router.get(
    "/me",
    response_model=MeResponse,
    summary="Return currently authenticated user and role-specific profile",
)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> MeResponse:
    student_profile = None
    recruiter_profile = None
    if current_user.role == UserRole.STUDENT:
        profile = profile_service.get_or_create_student_profile(db, current_user)
        student_profile = StudentProfileResponse.model_validate(profile)
    elif current_user.role == UserRole.HR:
        profile = profile_service.get_or_create_recruiter_profile(db, current_user)
        recruiter_profile = RecruiterProfileResponse.model_validate(profile)

    return MeResponse(
        user=UserResponse.model_validate(current_user),
        student_profile=student_profile,
        recruiter_profile=recruiter_profile,
    )


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    dependencies=[Depends(rate_limit_auth("forgot_password"))],
    summary="Request a password reset link",
)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> MessageResponse:
    message = auth_service.create_password_reset(
        db,
        payload.email,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return MessageResponse(message=message)


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    dependencies=[Depends(rate_limit_auth("reset_password"))],
    summary="Reset password using a single-use reset token",
)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> MessageResponse:
    message = auth_service.reset_password_with_token(
        db,
        raw_token=payload.token,
        new_password=payload.new_password,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return MessageResponse(message=message)
