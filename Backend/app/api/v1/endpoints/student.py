"""Student-only portal endpoints protected by RBAC."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import require_student
from app.database.connections.postgres import get_db_session
from app.models.user import User
from app.schemas.student import StudentProfileResponse, StudentProfileUpdateRequest
from app.services import profile_service

router = APIRouter(prefix="/student", tags=["Student"])


@router.get(
    "/profile",
    response_model=StudentProfileResponse,
    summary="Get authenticated student profile",
)
def get_student_profile(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> StudentProfileResponse:
    profile = profile_service.get_or_create_student_profile(db, current_user)
    return StudentProfileResponse.model_validate(profile)


@router.put(
    "/profile",
    response_model=StudentProfileResponse,
    summary="Update authenticated student profile",
)
def update_student_profile(
    payload: StudentProfileUpdateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> StudentProfileResponse:
    profile = profile_service.update_student_profile(db, current_user, payload)
    return StudentProfileResponse.model_validate(profile)
