"""HR batch resume screening, ranking, candidate comparison, and CSV export APIs."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, Request, Response, UploadFile, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.dependencies import require_hr
from app.core.rate_limit import get_client_ip
from app.database.connections.postgres import get_db_session
from app.matching_engine.jd_parser import parse_job_description
from app.models.batch_screening import BatchScreening
from app.models.candidate_match import CandidateAnalysis
from app.models.job import JobDescription
from app.models.resume import Resume
from app.models.resume_analysis import Analysis
from app.models.user import User
from app.schemas.resume_intelligence import CreateBatchScreeningRequest
from app.services.analysis_service import ingest_and_parse_resume, serialize_analysis_detail
from app.services.batch_screening_service import build_candidate_summary_row, process_batch_screening
from app.services.report_service import generate_screening_csv

router = APIRouter(prefix="/screening", tags=["Batch Screening"])


def _get_owned_batch(db: Session, batch_id: UUID, recruiter_id: UUID) -> BatchScreening:
    batch = db.get(BatchScreening, batch_id)
    if batch is None or batch.recruiter_id != recruiter_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Screening batch not found.")
    return batch


@router.get("/", summary="List batch screening sessions owned by the recruiter")
def list_batches(
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(BatchScreening, JobDescription)
        .join(JobDescription, BatchScreening.job_description_id == JobDescription.id)
        .where(BatchScreening.recruiter_id == current_user.id)
        .order_by(desc(BatchScreening.created_at))
    ).all()
    return [
        {
            "id": str(b.id),
            "title": b.title,
            "job_title": jd.title,
            "job_description_id": str(jd.id),
            "status": b.status,
            "total_resumes": b.total_resumes,
            "processed_resumes": b.processed_resumes,
            "failed_resumes": b.failed_resumes,
            "created_at": b.created_at.isoformat(),
        }
        for b, jd in rows
    ]


@router.post("/create", status_code=status.HTTP_201_CREATED, summary="Create an HR batch screening session")
def create_batch(
    payload: CreateBatchScreeningRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    jd: JobDescription | None = None
    if payload.job_description_id:
        try:
            jd_uuid = UUID(payload.job_description_id)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid job_description_id.")
        jd = db.get(JobDescription, jd_uuid)
        if jd is None or jd.owner_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    elif payload.raw_description and len(payload.raw_description.strip()) >= 20:
        parsed_jd = parse_job_description(payload.raw_description, explicit_title=payload.job_title or payload.title)
        jd = JobDescription(
            owner_id=current_user.id,
            title=(payload.job_title or payload.title).strip(),
            company_name=payload.company_name.strip() if payload.company_name else None,
            raw_description=payload.raw_description.strip(),
            parsed_requirements=parsed_jd,
        )
        db.add(jd)
        db.flush()
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either job_description_id or raw_description (at least 20 characters).",
        )

    batch = BatchScreening(
        recruiter_id=current_user.id,
        job_description_id=jd.id,
        title=payload.title.strip(),
        status="created",
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    return {
        "id": str(batch.id),
        "title": batch.title,
        "job_title": jd.title,
        "job_description_id": str(jd.id),
        "status": batch.status,
        "total_resumes": batch.total_resumes,
        "processed_resumes": batch.processed_resumes,
        "failed_resumes": batch.failed_resumes,
        "created_at": batch.created_at.isoformat(),
    }


@router.post("/{batch_id}/upload", summary="Upload multiple resumes into a screening batch")
async def upload_batch_resumes(
    batch_id: UUID,
    request: Request,
    files: list[UploadFile] = File(...),
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    settings = get_settings()
    batch = _get_owned_batch(db, batch_id, current_user.id)

    if batch.total_resumes + len(files) > settings.max_batch_resumes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Batch limit exceeded. Maximum {settings.max_batch_resumes} resumes per screening batch.",
        )

    uploaded_items: list[dict[str, Any]] = []
    rejected_items: list[dict[str, str]] = []
    existing_resume_ids = set(
        db.execute(
            select(CandidateAnalysis.resume_id).where(CandidateAnalysis.batch_id == batch.id)
        ).scalars().all()
    )

    for upload in files:
        try:
            resume, _is_dup = await ingest_and_parse_resume(
                db,
                current_user,
                upload,
                ip_address=get_client_ip(request),
                user_agent=request.headers.get("user-agent"),
            )
            if resume.id in existing_resume_ids:
                rejected_items.append({"filename": upload.filename or "file", "reason": "Duplicate resume already in batch."})
                continue
            existing_resume_ids.add(resume.id)

            personal = (resume.parsed_data or {}).get("personal_info", {})
            cand_name = personal.get("full_name") or resume.original_filename.rsplit(".", 1)[0]
            cand = CandidateAnalysis(
                batch_id=batch.id,
                resume_id=resume.id,
                candidate_name=str(cand_name)[:200],
                candidate_email=personal.get("email"),
                processing_status="failed" if resume.parsing_status == "failed" else "pending",
                error_message=resume.parsing_error if resume.parsing_status == "failed" else None,
            )
            db.add(cand)
            db.flush()
            uploaded_items.append({
                "candidate_id": str(cand.id),
                "resume_id": str(resume.id),
                "filename": resume.original_filename,
                "candidate_name": cand.candidate_name,
                "parsing_status": resume.parsing_status,
            })
        except HTTPException as exc:
            rejected_items.append({"filename": upload.filename or "file", "reason": str(exc.detail)})
        except Exception as exc:
            rejected_items.append({"filename": upload.filename or "file", "reason": f"Upload failed: {type(exc).__name__}"})

    total = len(
        db.execute(select(CandidateAnalysis.id).where(CandidateAnalysis.batch_id == batch.id)).all()
    )
    batch.total_resumes = total
    db.add(batch)
    db.commit()
    db.refresh(batch)

    return {
        "batch_id": str(batch.id),
        "total_resumes": batch.total_resumes,
        "uploaded": uploaded_items,
        "rejected": rejected_items,
    }


@router.post("/{batch_id}/process", summary="Process all pending resumes in a batch against the JD")
def trigger_batch_processing(
    batch_id: UUID,
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False, description="Run synchronously when needed by small batches/tests"),
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    batch = _get_owned_batch(db, batch_id, current_user.id)
    bind = db.get_bind()
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=bind)

    if sync:
        process_batch_screening(batch.id, session_factory)
        db.refresh(batch)
    else:
        batch.status = "queued"
        db.add(batch)
        db.commit()
        background_tasks.add_task(process_batch_screening, batch.id, session_factory)

    return {
        "batch_id": str(batch.id),
        "status": batch.status,
        "total_resumes": batch.total_resumes,
        "processed_resumes": batch.processed_resumes,
        "failed_resumes": batch.failed_resumes,
    }


@router.get("/{batch_id}/status", summary="Get live status of a batch screening session")
def get_batch_status(
    batch_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    batch = _get_owned_batch(db, batch_id, current_user.id)
    jd = db.get(JobDescription, batch.job_description_id)
    return {
        "id": str(batch.id),
        "title": batch.title,
        "job_title": jd.title if jd else "",
        "status": batch.status,
        "total_resumes": batch.total_resumes,
        "processed_resumes": batch.processed_resumes,
        "failed_resumes": batch.failed_resumes,
        "created_at": batch.created_at.isoformat(),
    }


@router.get("/{batch_id}/results", summary="Get ranked candidate screening results with search/filter/pagination")
def get_batch_results(
    batch_id: UUID,
    search: str | None = Query(default=None),
    sort: str = Query(default="highest", pattern="^(highest|lowest|skills|experience)$"),
    filter_by: str = Query(default="all", pattern="^(all|strong_skills|missing_mandatory|completed|failed)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    batch = _get_owned_batch(db, batch_id, current_user.id)
    jd = db.get(JobDescription, batch.job_description_id)

    entries = db.execute(
        select(CandidateAnalysis).where(CandidateAnalysis.batch_id == batch.id)
    ).scalars().all()

    rows: list[dict[str, Any]] = []
    for cand in entries:
        analysis = db.get(Analysis, cand.analysis_id) if cand.analysis_id else None
        rows.append(build_candidate_summary_row(cand, analysis))

    # Compute overall batch stats before filtering
    completed_scores = [r["match_score"] for r in rows if r["processing_status"] in ("completed", "ocr_required")]
    highest_score = max(completed_scores) if completed_scores else 0.0
    average_score = round(sum(completed_scores) / len(completed_scores), 1) if completed_scores else 0.0

    # Assign objective rank based on match_score desc
    ranked_all = sorted(rows, key=lambda r: (r["processing_status"] != "failed", r["match_score"]), reverse=True)
    for idx, r in enumerate(ranked_all, start=1):
        r["rank"] = idx

    # Filtering
    filtered = ranked_all
    if search and search.strip():
        q = search.strip().lower()
        filtered = [
            r for r in filtered
            if q in r["candidate_name"].lower() or q in (r["candidate_email"] or "").lower()
        ]
    if filter_by == "strong_skills":
        filtered = [r for r in filtered if (r["skills_score"] or 0) >= 70]
    elif filter_by == "missing_mandatory":
        filtered = [r for r in filtered if len(r["missing_mandatory_skills"]) > 0]
    elif filter_by == "completed":
        filtered = [r for r in filtered if r["processing_status"] == "completed"]
    elif filter_by == "failed":
        filtered = [r for r in filtered if r["processing_status"] == "failed"]

    # Sorting
    if sort == "lowest":
        filtered.sort(key=lambda r: r["match_score"])
    elif sort == "skills":
        filtered.sort(key=lambda r: (r["skills_score"] or 0), reverse=True)
    elif sort == "experience":
        filtered.sort(key=lambda r: (r["experience_score"] or 0), reverse=True)
    else:
        filtered.sort(key=lambda r: (r["processing_status"] != "failed", r["match_score"]), reverse=True)

    total_filtered = len(filtered)
    start = (page - 1) * page_size
    paginated = filtered[start: start + page_size]

    return {
        "batch": {
            "id": str(batch.id),
            "title": batch.title,
            "job_title": jd.title if jd else "",
            "status": batch.status,
            "total_resumes": batch.total_resumes,
            "processed_resumes": batch.processed_resumes,
            "failed_resumes": batch.failed_resumes,
            "highest_score": highest_score,
            "average_score": average_score,
        },
        "total": total_filtered,
        "page": page,
        "page_size": page_size,
        "items": paginated,
    }


@router.get("/{batch_id}/candidates/{candidate_id}", summary="Get detailed explainable report for one candidate")
def get_candidate_detail(
    batch_id: UUID,
    candidate_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    batch = _get_owned_batch(db, batch_id, current_user.id)
    cand = db.get(CandidateAnalysis, candidate_id)
    if cand is None or cand.batch_id != batch.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found in batch.")
    if cand.analysis_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=cand.error_message or "Candidate analysis is not completed yet.",
        )
    analysis = db.get(Analysis, cand.analysis_id)
    resume = db.get(Resume, cand.resume_id)
    jd = db.get(JobDescription, batch.job_description_id)
    if analysis is None or resume is None or jd is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis details missing.")

    detail = serialize_analysis_detail(analysis, resume, jd)
    detail["candidate_id"] = str(cand.id)
    detail["batch_id"] = str(batch.id)
    # Suggest interview discussion areas grounded strictly in gaps/unverified mentions
    discussion_areas = []
    for ev in detail["skill_evidence"]:
        if ev["match_status"] == "mentioned":
            discussion_areas.append(f"Explore hands-on depth with {ev['skill_name']} (listed without project context).")
        elif ev["requirement_type"] == "mandatory" and ev["match_status"] == "not_found":
            discussion_areas.append(f"Assess familiarity or learning readiness for mandatory skill: {ev['skill_name']}.")
    detail["interview_discussion_areas"] = discussion_areas[:6]
    return detail


@router.get("/{batch_id}/compare", summary="Compare 2–4 candidates from the same batch side-by-side")
def compare_candidates(
    batch_id: UUID,
    candidate_ids: str = Query(..., description="Comma-separated list of 2 to 4 candidate UUIDs"),
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    batch = _get_owned_batch(db, batch_id, current_user.id)
    raw_ids = [x.strip() for x in candidate_ids.split(",") if x.strip()]
    if not (2 <= len(raw_ids) <= 4):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Select between 2 and 4 candidates to compare.",
        )

    compared: list[dict[str, Any]] = []
    for rid in raw_ids:
        try:
            cid = UUID(rid)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid candidate ID: {rid}")
        cand = db.get(CandidateAnalysis, cid)
        if cand is None or cand.batch_id != batch.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found in batch.")
        analysis = db.get(Analysis, cand.analysis_id) if cand.analysis_id else None
        compared.append(build_candidate_summary_row(cand, analysis))

    return {
        "batch_id": str(batch.id),
        "candidates": compared,
        "disclaimer": (
            "Comparison highlights observed job-related signals to support human recruiter judgment. "
            "Candidates are never automatically rejected by score thresholds."
        ),
    }


@router.get("/{batch_id}/export", summary="Export batch screening results as CSV")
def export_batch_csv(
    batch_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> Response:
    batch = _get_owned_batch(db, batch_id, current_user.id)
    entries = db.execute(
        select(CandidateAnalysis).where(CandidateAnalysis.batch_id == batch.id)
    ).scalars().all()
    rows = []
    for cand in entries:
        analysis = db.get(Analysis, cand.analysis_id) if cand.analysis_id else None
        rows.append(build_candidate_summary_row(cand, analysis))
    rows.sort(key=lambda r: (r["processing_status"] != "failed", r["match_score"]), reverse=True)

    csv_rows = []
    for idx, r in enumerate(rows, start=1):
        csv_rows.append({
            "rank": idx,
            "candidate_name": r["candidate_name"],
            "candidate_email": r["candidate_email"] or "",
            "processing_status": r["processing_status"],
            "match_score": r["match_score"],
            "resume_quality_score": r["resume_quality_score"],
            "evidence_coverage_score": r["evidence_coverage_score"],
            "skills_score": r["skills_score"] if r["skills_score"] is not None else "N/A",
            "experience_score": r["experience_score"] if r["experience_score"] is not None else "N/A",
            "mandatory_matched": r["mandatory_matched"],
            "mandatory_total": r["mandatory_total"],
            "matched_skills": "; ".join(r["matched_skills"]),
            "missing_skills": "; ".join(r["missing_skills"]),
        })

    csv_text = generate_screening_csv(csv_rows)
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="verityhire-screening-{str(batch.id)[:8]}.csv"'},
    )
