"""Job Description parsing, creation, and listing endpoints."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connections.postgres import get_db_session
from app.matching_engine.jd_parser import parse_job_description
from app.models.job import JobDescription
from app.models.user import User
from app.resume_parser.parser_factory import parse_document
from app.schemas.resume_intelligence import CreateJobRequest, ParseJDRequest
from app.services.storage_service import read_upload_safely, validate_document_bytes

router = APIRouter(prefix="/jobs", tags=["Jobs"])


def _serialize_jd(jd: JobDescription) -> dict[str, Any]:
    return {
        "id": str(jd.id),
        "title": jd.title,
        "company_name": jd.company_name,
        "raw_description": jd.raw_description,
        "parsed_requirements": jd.parsed_requirements or {},
        "created_at": jd.created_at.isoformat(),
        "updated_at": jd.updated_at.isoformat(),
    }


@router.post("/parse-description", summary="Parse pasted job description text into structured requirements")
def parse_description(
    payload: ParseJDRequest,
    _current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    return parse_job_description(payload.raw_description, explicit_title=payload.title)


@router.post("/parse-file", summary="Extract and parse a PDF/DOCX job description file")
async def parse_description_file(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    _current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    content = await read_upload_safely(file)
    _, file_type = validate_document_bytes(content, file.filename, file.content_type)
    doc = parse_document(content, file_type)
    if doc.is_scanned_suspect:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Job description file has insufficient selectable text. Upload a text-selectable PDF/DOCX or paste text.",
        )
    parsed = parse_job_description(doc.text, explicit_title=title)
    return {"raw_description": doc.text, "parsed_requirements": parsed}


@router.post("/", status_code=status.HTTP_201_CREATED, summary="Save a structured job description")
def create_job(
    payload: CreateJobRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    parsed = parse_job_description(payload.raw_description, explicit_title=payload.title)
    jd = JobDescription(
        owner_id=current_user.id,
        title=payload.title.strip(),
        company_name=payload.company_name.strip() if payload.company_name else None,
        raw_description=payload.raw_description.strip(),
        parsed_requirements=parsed,
    )
    db.add(jd)
    db.commit()
    db.refresh(jd)
    return _serialize_jd(jd)


@router.get("/", summary="List job descriptions owned by the authenticated user")
def list_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(JobDescription)
        .where(JobDescription.owner_id == current_user.id)
        .order_by(desc(JobDescription.created_at))
    ).scalars().all()
    return [_serialize_jd(j) for j in rows]


@router.get("/{job_id}", summary="Get a single owned job description")
def get_job(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    jd = db.get(JobDescription, job_id)
    if jd is None or jd.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    return _serialize_jd(jd)
