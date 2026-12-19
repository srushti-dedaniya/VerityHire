"""HR Job Posting Management & Student Job Discovery / Saved Jobs APIs."""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_hr, require_student
from app.database.connections.postgres import get_db_session
from app.matching_engine.jd_parser import parse_job_description
from app.models.application import JobApplication
from app.models.job import JobDescription
from app.models.job_posting import JobPosting, SavedJob
from app.models.recruiter_profile import RecruiterProfile
from app.models.user import User
from app.services.job_match_service import compute_job_match_preview

router = APIRouter(tags=["Job Postings & Discovery"])


class JobPostingPayload(BaseModel):
    title: str = Field(min_length=2, max_length=250)
    company_name: str | None = Field(default=None, max_length=200)
    department: str | None = Field(default=None, max_length=150)
    description: str = Field(min_length=20, max_length=50000)
    responsibilities: list[str] = Field(default_factory=list)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    min_qualifications: str | None = None
    degree_requirements: str | None = None
    experience_level: str = "entry"
    min_experience_years: float | None = Field(default=None, ge=0, le=50)
    employment_type: str = "full_time"
    work_mode: str = "hybrid"
    location: str | None = None
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    salary_currency: str = "INR"
    openings_count: int = Field(default=1, ge=1, le=500)
    application_deadline: datetime | None = None
    requires_assessment: bool = False
    requires_interview: bool = True


def _serialize_job(
    job: JobPosting,
    *,
    application_count: int = 0,
    is_saved: bool = False,
    has_applied: bool = False,
    match_preview: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "id": str(job.id),
        "recruiter_id": str(job.recruiter_id),
        "job_description_id": str(job.job_description_id) if job.job_description_id else None,
        "title": job.title,
        "company_name": job.company_name,
        "department": job.department,
        "description": job.description,
        "responsibilities": job.responsibilities,
        "required_skills": job.required_skills,
        "preferred_skills": job.preferred_skills,
        "min_qualifications": job.min_qualifications,
        "degree_requirements": job.degree_requirements,
        "experience_level": job.experience_level,
        "min_experience_years": job.min_experience_years,
        "employment_type": job.employment_type,
        "work_mode": job.work_mode,
        "location": job.location,
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "salary_currency": job.salary_currency,
        "openings_count": job.openings_count,
        "application_deadline": job.application_deadline.isoformat() if job.application_deadline else None,
        "requires_assessment": job.requires_assessment,
        "requires_interview": job.requires_interview,
        "status": job.status,
        "published_at": job.published_at.isoformat() if job.published_at else None,
        "created_at": job.created_at.isoformat(),
        "updated_at": job.updated_at.isoformat(),
        "application_count": application_count,
        "is_saved": is_saved,
        "has_applied": has_applied,
        "match_preview": match_preview,
    }


def _get_owned_posting(db: Session, job_id: UUID, recruiter_id: UUID) -> JobPosting:
    job = db.get(JobPosting, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found.")
    if job.recruiter_id != recruiter_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to manage this job posting.")
    return job


# ---------------- HR Job Posting CRUD ---------------- #

@router.post("/hr/jobs/", status_code=status.HTTP_201_CREATED, summary="Create a draft job posting (HR)")
def create_hr_job(
    payload: JobPostingPayload,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    rec_profile = db.execute(
        select(RecruiterProfile).where(RecruiterProfile.user_id == current_user.id)
    ).scalar_one_or_none()
    company_name = (payload.company_name or (rec_profile.company_name if rec_profile else "Organization")).strip()

    parsed = parse_job_description(payload.description, explicit_title=payload.title)
    req_skills = payload.required_skills or parsed.get("required_skills", [])
    pref_skills = payload.preferred_skills or parsed.get("preferred_skills", [])
    parsed["required_skills"] = req_skills
    parsed["preferred_skills"] = pref_skills

    jd = JobDescription(
        owner_id=current_user.id,
        title=payload.title.strip(),
        company_name=company_name,
        raw_description=payload.description.strip(),
        parsed_requirements=parsed,
    )
    db.add(jd)
    db.flush()

    deadline = payload.application_deadline
    if deadline and deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)

    posting = JobPosting(
        recruiter_id=current_user.id,
        company_id=rec_profile.company_id if rec_profile else None,
        job_description_id=jd.id,
        title=payload.title.strip(),
        company_name=company_name,
        department=payload.department,
        description=payload.description.strip(),
        responsibilities=payload.responsibilities or parsed.get("responsibilities", []),
        required_skills=req_skills,
        preferred_skills=pref_skills,
        min_qualifications=payload.min_qualifications,
        degree_requirements=payload.degree_requirements,
        experience_level=payload.experience_level,
        min_experience_years=payload.min_experience_years,
        employment_type=payload.employment_type,
        work_mode=payload.work_mode,
        location=payload.location,
        salary_min=payload.salary_min,
        salary_max=payload.salary_max,
        salary_currency=payload.salary_currency,
        openings_count=payload.openings_count,
        application_deadline=deadline,
        requires_assessment=payload.requires_assessment,
        requires_interview=payload.requires_interview,
        status="draft",
    )
    db.add(posting)
    db.commit()
    db.refresh(posting)
    return _serialize_job(posting)


@router.get("/hr/jobs/", summary="List all job postings owned by authenticated HR user")
def list_hr_jobs(
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    stmt = select(JobPosting).where(JobPosting.recruiter_id == current_user.id)
    if status_filter:
        stmt = stmt.where(JobPosting.status == status_filter)
    jobs = db.execute(stmt.order_by(desc(JobPosting.created_at))).scalars().all()

    out = []
    for job in jobs:
        app_count = db.execute(
            select(func.count(JobApplication.id)).where(JobApplication.job_id == job.id)
        ).scalar_one()
        out.append(_serialize_job(job, application_count=app_count))
    return out


@router.put("/hr/jobs/{job_id}", summary="Edit an owned job posting (HR)")
def update_hr_job(
    job_id: UUID,
    payload: JobPostingPayload,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    job = _get_owned_posting(db, job_id, current_user.id)
    data = payload.model_dump()
    if data.get("application_deadline") and data["application_deadline"].tzinfo is None:
        data["application_deadline"] = data["application_deadline"].replace(tzinfo=timezone.utc)
    if not data.get("company_name"):
        data["company_name"] = job.company_name
    for k, v in data.items():
        setattr(job, k, v)
    if job.job_description_id:
        jd = db.get(JobDescription, job.job_description_id)
        if jd:
            jd.title = job.title
            jd.raw_description = job.description
            parsed = parse_job_description(job.description, explicit_title=job.title)
            if job.required_skills:
                parsed["required_skills"] = job.required_skills
            if job.preferred_skills:
                parsed["preferred_skills"] = job.preferred_skills
            jd.parsed_requirements = parsed
    db.commit()
    db.refresh(job)
    return _serialize_job(job)


@router.delete("/hr/jobs/{job_id}", summary="Delete an owned draft/closed job posting (HR)")
def delete_hr_job(
    job_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, str]:
    job = _get_owned_posting(db, job_id, current_user.id)
    db.delete(job)
    db.commit()
    return {"message": "Job posting deleted."}


@router.post("/hr/jobs/{job_id}/publish", summary="Publish a job posting so students can apply")
def publish_hr_job(
    job_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    job = _get_owned_posting(db, job_id, current_user.id)
    job.status = "published"
    job.published_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(job)
    return _serialize_job(job)


@router.post("/hr/jobs/{job_id}/pause", summary="Pause applications on a published job posting")
def pause_hr_job(
    job_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    job = _get_owned_posting(db, job_id, current_user.id)
    job.status = "paused"
    db.commit()
    db.refresh(job)
    return _serialize_job(job)


@router.post("/hr/jobs/{job_id}/close", summary="Close applications on a job posting")
def close_hr_job(
    job_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    job = _get_owned_posting(db, job_id, current_user.id)
    job.status = "closed"
    db.commit()
    db.refresh(job)
    return _serialize_job(job)


@router.post("/hr/jobs/{job_id}/archive", summary="Archive a job posting")
def archive_hr_job(
    job_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    job = _get_owned_posting(db, job_id, current_user.id)
    job.status = "archived"
    db.commit()
    db.refresh(job)
    return _serialize_job(job)


@router.post("/hr/jobs/{job_id}/duplicate", status_code=status.HTTP_201_CREATED, summary="Duplicate an existing job posting as draft")
def duplicate_hr_job(
    job_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    src = _get_owned_posting(db, job_id, current_user.id)
    clone = JobPosting(
        recruiter_id=current_user.id,
        company_id=src.company_id,
        job_description_id=src.job_description_id,
        title=f"{src.title} (Copy)",
        company_name=src.company_name,
        department=src.department,
        description=src.description,
        responsibilities=list(src.responsibilities or []),
        required_skills=list(src.required_skills or []),
        preferred_skills=list(src.preferred_skills or []),
        min_qualifications=src.min_qualifications,
        degree_requirements=src.degree_requirements,
        experience_level=src.experience_level,
        min_experience_years=src.min_experience_years,
        employment_type=src.employment_type,
        work_mode=src.work_mode,
        location=src.location,
        salary_min=src.salary_min,
        salary_max=src.salary_max,
        salary_currency=src.salary_currency,
        openings_count=src.openings_count,
        requires_assessment=src.requires_assessment,
        requires_interview=src.requires_interview,
        status="draft",
    )
    db.add(clone)
    db.commit()
    db.refresh(clone)
    return _serialize_job(clone)


# ---------------- Student Job Discovery ---------------- #

@router.get("/job-postings/", summary="Browse published job postings with filters, pagination, and match indicators")
def discover_jobs(
    search: str | None = Query(default=None),
    location: str | None = Query(default=None),
    work_mode: str | None = Query(default=None),
    employment_type: str | None = Query(default=None),
    experience_level: str | None = Query(default=None),
    skill: str | None = Query(default=None),
    sort: str = Query(default="newest", pattern="^(newest|deadline|relevance)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    stmt = select(JobPosting).where(JobPosting.status == "published")
    if search and search.strip():
        q = f"%{search.strip()}%"
        stmt = stmt.where(or_(JobPosting.title.ilike(q), JobPosting.company_name.ilike(q), JobPosting.description.ilike(q)))
    if location and location.strip():
        stmt = stmt.where(JobPosting.location.ilike(f"%{location.strip()}%"))
    if work_mode:
        stmt = stmt.where(JobPosting.work_mode == work_mode)
    if employment_type:
        stmt = stmt.where(JobPosting.employment_type == employment_type)
    if experience_level:
        stmt = stmt.where(JobPosting.experience_level == experience_level)

    jobs = db.execute(stmt.order_by(desc(JobPosting.published_at), desc(JobPosting.created_at))).scalars().all()
    if skill and skill.strip():
        sk_low = skill.strip().lower()
        jobs = [
            j for j in jobs
            if any(sk_low in s.lower() for s in (*(j.required_skills or []), *(j.preferred_skills or [])))
        ]

    saved_ids: set[UUID] = set()
    applied_ids: set[UUID] = set()
    if current_user.role.value == "STUDENT":
        saved_ids = set(
            db.execute(select(SavedJob.job_id).where(SavedJob.student_id == current_user.id)).scalars().all()
        )
        applied_ids = set(
            db.execute(select(JobApplication.job_id).where(JobApplication.candidate_id == current_user.id)).scalars().all()
        )

    serialized = []
    for j in jobs:
        preview = (
            compute_job_match_preview(db, student_id=current_user.id, job=j)
            if current_user.role.value == "STUDENT"
            else None
        )
        serialized.append(
            _serialize_job(
                j,
                is_saved=j.id in saved_ids,
                has_applied=j.id in applied_ids,
                match_preview=preview,
            )
        )

    if sort == "deadline":
        serialized.sort(key=lambda x: (x["application_deadline"] is None, x["application_deadline"] or ""))
    elif sort == "relevance":
        serialized.sort(
            key=lambda x: ((x["match_preview"] or {}).get("match_indicator_percent") or -1),
            reverse=True,
        )

    total = len(serialized)
    start = (page - 1) * page_size
    return {"total": total, "page": page, "page_size": page_size, "items": serialized[start: start + page_size]}


@router.get("/job-postings/{job_id}", summary="Get job posting detail (published or owning HR)")
def get_job_posting_detail(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    job = db.get(JobPosting, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found.")
    if job.status != "published" and job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found.")

    is_saved = False
    has_applied = False
    preview = None
    if current_user.role.value == "STUDENT":
        is_saved = db.execute(
            select(SavedJob.id).where(SavedJob.student_id == current_user.id, SavedJob.job_id == job.id)
        ).scalar_one_or_none() is not None
        has_applied = db.execute(
            select(JobApplication.id).where(JobApplication.candidate_id == current_user.id, JobApplication.job_id == job.id)
        ).scalar_one_or_none() is not None
        preview = compute_job_match_preview(db, student_id=current_user.id, job=job)
    return _serialize_job(job, is_saved=is_saved, has_applied=has_applied, match_preview=preview)


# ---------------- Saved Jobs (Student) ---------------- #

@router.post("/student/saved-jobs/{job_id}", status_code=status.HTTP_201_CREATED, summary="Bookmark a published job")
def save_job(
    job_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, str]:
    job = db.get(JobPosting, job_id)
    if job is None or job.status != "published":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Published job not found.")
    existing = db.execute(
        select(SavedJob).where(SavedJob.student_id == current_user.id, SavedJob.job_id == job.id)
    ).scalar_one_or_none()
    if existing is None:
        db.add(SavedJob(student_id=current_user.id, job_id=job.id))
        db.commit()
    return {"message": "Job saved."}


@router.delete("/student/saved-jobs/{job_id}", summary="Remove a saved job bookmark")
def unsave_job(
    job_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, str]:
    row = db.execute(
        select(SavedJob).where(SavedJob.student_id == current_user.id, SavedJob.job_id == job_id)
    ).scalar_one_or_none()
    if row is not None:
        db.delete(row)
        db.commit()
    return {"message": "Job removed from saved list."}


@router.get("/student/saved-jobs/", summary="List student's saved jobs")
def list_saved_jobs(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(JobPosting)
        .join(SavedJob, SavedJob.job_id == JobPosting.id)
        .where(SavedJob.student_id == current_user.id)
        .order_by(desc(SavedJob.created_at))
    ).scalars().all()
    applied_ids = set(
        db.execute(select(JobApplication.job_id).where(JobApplication.candidate_id == current_user.id)).scalars().all()
    )
    return [
        _serialize_job(
            j,
            is_saved=True,
            has_applied=j.id in applied_ids,
            match_preview=compute_job_match_preview(db, student_id=current_user.id, job=j),
        )
        for j in rows
    ]
