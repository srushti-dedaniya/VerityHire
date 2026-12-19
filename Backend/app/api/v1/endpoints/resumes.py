"""Secure resume upload, listing, inspection, and deletion endpoints."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.rate_limit import get_client_ip, rate_limit_scope
from app.database.connections.postgres import get_db_session
from app.models.resume import Resume
from app.models.user import User
from app.services.analysis_service import ingest_and_parse_resume
from app.services.storage_service import get_storage

router = APIRouter(prefix="/resumes", tags=["Resumes"])


def _serialize_resume(resume: Resume, include_text: bool = False) -> dict[str, Any]:
    parsed = resume.parsed_data or {}
    payload: dict[str, Any] = {
        "id": str(resume.id),
        "original_filename": resume.original_filename,
        "file_type": resume.file_type,
        "file_size": resume.file_size,
        "file_hash": resume.file_hash,
        "parsing_status": resume.parsing_status,
        "parsing_error": resume.parsing_error,
        "extraction_confidence": parsed.get("extraction_confidence"),
        "personal_info": parsed.get("personal_info", {}),
        "skills": parsed.get("skills", {}),
        "education": parsed.get("education", []),
        "experience": parsed.get("experience", []),
        "projects": parsed.get("projects", []),
        "certifications": parsed.get("certifications", []),
        "achievements": parsed.get("achievements", []),
        "layout_analysis": parsed.get("layout_analysis"),
        "created_at": resume.created_at.isoformat(),
        "updated_at": resume.updated_at.isoformat(),
    }
    if include_text:
        payload["extracted_text"] = resume.extracted_text
    return payload


@router.post(
    "/upload",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_scope("resume_upload"))],
    summary="Upload and parse a PDF or DOCX resume",
)
async def upload_resume(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    resume, is_duplicate = await ingest_and_parse_resume(
        db,
        current_user,
        file,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    data = _serialize_resume(resume)
    data["is_duplicate"] = is_duplicate
    return data


@router.get("/", summary="List resumes owned by the authenticated user")
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(Resume)
        .where(Resume.user_id == current_user.id)
        .order_by(desc(Resume.created_at))
    ).scalars().all()
    return [_serialize_resume(r) for r in rows]


@router.get("/{resume_id}", summary="Get parsed resume details (owner only)")
def get_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return _serialize_resume(resume, include_text=True)


@router.delete("/{resume_id}", status_code=status.HTTP_200_OK, summary="Delete an owned resume and private file")
def delete_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, str]:
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    storage_path = resume.storage_path
    db.delete(resume)
    db.commit()
    get_storage().delete(storage_path)
    return {"message": "Resume deleted successfully."}
