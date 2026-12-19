"""HR / Recruiter-only portal endpoints protected by RBAC."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import require_hr
from app.database.connections.postgres import get_db_session
from app.models.user import User
from app.schemas.recruiter import RecruiterProfileResponse, RecruiterProfileUpdateRequest
from app.services import profile_service

router = APIRouter(prefix="/recruiter", tags=["Recruiter"])


@router.get(
    "/profile",
    response_model=RecruiterProfileResponse,
    summary="Get authenticated recruiter profile",
)
def get_recruiter_profile(
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> RecruiterProfileResponse:
    profile = profile_service.get_or_create_recruiter_profile(db, current_user)
    return RecruiterProfileResponse.model_validate(profile)


@router.put(
    "/profile",
    response_model=RecruiterProfileResponse,
    summary="Update authenticated recruiter profile",
)
def update_recruiter_profile(
    payload: RecruiterProfileUpdateRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> RecruiterProfileResponse:
    profile = profile_service.update_recruiter_profile(db, current_user, payload)
    return RecruiterProfileResponse.model_validate(profile)
