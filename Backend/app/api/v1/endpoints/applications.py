"""Student Application Submission & HR Recruitment Pipeline / Kanban APIs."""

from datetime import datetime, timezone
from typing import Any
import uuid
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import require_hr, require_student
from app.core.rate_limit import rate_limit_scope
from app.database.connections.postgres import get_db_session
from app.models.application import ApplicationStatusHistory, HRApplicationNote, JobApplication
from app.models.assessment import Assessment, AssessmentAssignment
from app.models.interview import Interview
from app.models.job import JobDescription
from app.models.job_posting import JobPosting
from app.models.resume import Resume
from app.models.resume_analysis import Analysis
from app.models.user import User
from app.services.analysis_service import run_resume_jd_analysis
from app.services.audit_service import record_audit_event
from app.services.notification_service import create_notification
from app.services.pipeline_service import (
    PIPELINE_STAGES,
    TERMINAL_STUDENT_WITHDRAW_BLOCKED,
    validate_stage_transition,
)

router = APIRouter(tags=["Applications & Pipeline"])


class SubmitApplicationRequest(BaseModel):
    job_id: UUID
    resume_id: UUID | None = None
    cover_note: str | None = Field(default=None, max_length=3000)


class ChangeStageRequest(BaseModel):
    new_status: str
    reason: str | None = Field(default=None, max_length=1000)


class AddNoteRequest(BaseModel):
    note_text: str = Field(min_length=1, max_length=4000)


class LinkAssessmentRequest(BaseModel):
    assignment_id: UUID


class LinkInterviewRequest(BaseModel):
    interview_id: UUID


def _serialize_application(db: Session, app_obj: JobApplication, include_hr_notes: bool = False) -> dict[str, Any]:
    job = db.get(JobPosting, app_obj.job_id)
    cand = db.get(User, app_obj.candidate_id)
    resume = db.get(Resume, app_obj.resume_id) if app_obj.resume_id else None
    assmt_status = None
    if app_obj.assessment_assignment_id:
        assign = db.get(AssessmentAssignment, app_obj.assessment_assignment_id)
        assmt_status = assign.status if assign else None
    iv_status = None
    if app_obj.interview_id:
        iv = db.get(Interview, app_obj.interview_id)
        iv_status = iv.status if iv else None

    data: dict[str, Any] = {
        "id": str(app_obj.id),
        "reference_id": app_obj.reference_id,
        "job_id": str(app_obj.job_id),
        "job_title": job.title if job else "Job",
        "company_name": job.company_name if job else "",
        "candidate_id": str(app_obj.candidate_id),
        "candidate_name": cand.full_name if cand else "Candidate",
        "candidate_email": cand.email if cand else None,
        "resume_id": str(app_obj.resume_id) if app_obj.resume_id else None,
        "resume_filename": resume.original_filename if resume else None,
        "analysis_id": str(app_obj.analysis_id) if app_obj.analysis_id else None,
        "assessment_assignment_id": str(app_obj.assessment_assignment_id) if app_obj.assessment_assignment_id else None,
        "assessment_status": assmt_status,
        "interview_id": str(app_obj.interview_id) if app_obj.interview_id else None,
        "interview_status": iv_status,
        "status": app_obj.status,
        "cover_note": app_obj.cover_note,
        "match_snapshot": app_obj.match_snapshot or {},
        "applied_at": app_obj.applied_at.isoformat(),
        "updated_at": app_obj.updated_at.isoformat(),
        "withdrawn_at": app_obj.withdrawn_at.isoformat() if app_obj.withdrawn_at else None,
        "history": [
            {
                "id": str(h.id),
                "previous_status": h.previous_status,
                "new_status": h.new_status,
                "reason": h.reason,
                "is_backward_move": h.is_backward_move,
                "created_at": h.created_at.isoformat(),
            }
            for h in app_obj.history
        ],
    }
    if include_hr_notes:
        data["notes"] = [
            {
                "id": str(n.id),
                "author_id": str(n.author_id) if n.author_id else None,
                "note_text": n.note_text,
                "created_at": n.created_at.isoformat(),
            }
            for n in app_obj.notes
        ]
    return data


@router.post(
    "/applications/",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_scope("application_submit", max_requests=25, window_seconds=60))],
    summary="Submit student application to a published job",
)
def submit_application(
    payload: SubmitApplicationRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    job = db.get(JobPosting, payload.job_id)
    if job is None or job.status != "published":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This job is not open for applications.",
        )
    if job.application_deadline and job.application_deadline <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The application deadline for this job has passed.",
        )

    existing = db.execute(
        select(JobApplication).where(
            JobApplication.job_id == job.id,
            JobApplication.candidate_id == current_user.id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already applied to this job.",
        )

    resume: Resume | None = None
    if payload.resume_id:
        resume = db.get(Resume, payload.resume_id)
        if resume is None or resume.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected resume not found.")
    else:
        resume = db.execute(
            select(Resume)
            .where(Resume.user_id == current_user.id, Resume.parsing_status.in_(["parsed", "ocr_required"]))
            .order_by(desc(Resume.created_at))
            .limit(1)
        ).scalar_one_or_none()

    # Reuse Phase B hybrid analysis engine when both parsed resume & JobDescription exist
    analysis_obj: Analysis | None = None
    match_snapshot: dict[str, Any] = {}
    if resume and job.job_description_id and resume.parsing_status != "failed":
        jd = db.get(JobDescription, job.job_description_id)
        if jd:
            try:
                analysis_obj = run_resume_jd_analysis(
                    db,
                    resume=resume,
                    job_description=jd,
                    owner_user_id=current_user.id,
                )
                match_snapshot = {
                    "match_score": analysis_obj.match_score,
                    "resume_quality_score": analysis_obj.resume_quality_score,
                    "evidence_coverage_score": analysis_obj.evidence_coverage_score,
                    "model_version": analysis_obj.model_version,
                }
            except Exception:
                match_snapshot = {}

    ref_id = f"VH-APP-{uuid.uuid4().hex[:8].upper()}"
    app_obj = JobApplication(
        reference_id=ref_id,
        job_id=job.id,
        candidate_id=current_user.id,
        resume_id=resume.id if resume else None,
        analysis_id=analysis_obj.id if analysis_obj else None,
        status="applied",
        cover_note=payload.cover_note.strip() if payload.cover_note else None,
        candidate_info={"full_name": current_user.full_name, "email": current_user.email},
        match_snapshot=match_snapshot,
    )
    db.add(app_obj)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You have already applied to this job.")

    db.add(
        ApplicationStatusHistory(
            application_id=app_obj.id,
            previous_status=None,
            new_status="applied",
            changed_by_id=current_user.id,
            reason="Application submitted by candidate.",
        )
    )
    create_notification(
        db,
        user_id=current_user.id,
        event_type="application.submitted",
        title=f"Application Submitted: {job.title}",
        message=f"Your application ({ref_id}) for {job.title} at {job.company_name} was received.",
        action_url=f"/student/applications/{app_obj.id}",
    )
    create_notification(
        db,
        user_id=job.recruiter_id,
        event_type="hr.application.new",
        title=f"New Application: {job.title}",
        message=f"{current_user.full_name} applied to {job.title} ({ref_id}).",
        action_url=f"/hr/applications/{app_obj.id}",
    )
    db.commit()
    db.refresh(app_obj)
    return _serialize_application(db, app_obj)


@router.get("/student/applications/", summary="List student's own applications")
def list_student_applications(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(JobApplication)
        .where(JobApplication.candidate_id == current_user.id)
        .order_by(desc(JobApplication.applied_at))
    ).scalars().all()
    return [_serialize_application(db, a) for a in rows]


@router.get("/student/applications/{application_id}", summary="View own application detail & timeline")
def get_student_application(
    application_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    app_obj = db.get(JobApplication, application_id)
    if app_obj is None or app_obj.candidate_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    return _serialize_application(db, app_obj)


@router.post("/student/applications/{application_id}/withdraw", summary="Withdraw own application before final decision")
def withdraw_application(
    application_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    app_obj = db.get(JobApplication, application_id)
    if app_obj is None or app_obj.candidate_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    if app_obj.status in TERMINAL_STUDENT_WITHDRAW_BLOCKED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot withdraw application in '{app_obj.status}' status.",
        )

    prev = app_obj.status
    app_obj.status = "withdrawn"
    app_obj.withdrawn_at = datetime.now(timezone.utc)
    db.add(
        ApplicationStatusHistory(
            application_id=app_obj.id,
            previous_status=prev,
            new_status="withdrawn",
            changed_by_id=current_user.id,
            reason="Withdrawn by candidate.",
        )
    )
    job = db.get(JobPosting, app_obj.job_id)
    if job:
        create_notification(
            db,
            user_id=job.recruiter_id,
            event_type="hr.application.withdrawn",
            title=f"Application Withdrawn: {job.title}",
            message=f"{current_user.full_name} withdrew application {app_obj.reference_id}.",
            action_url=f"/hr/jobs/{job.id}/pipeline",
        )
    db.commit()
    db.refresh(app_obj)
    return _serialize_application(db, app_obj)


# ---------------- HR Pipeline / Kanban Endpoints ---------------- #

@router.get("/hr/jobs/{job_id}/applications", summary="Get applications & Kanban pipeline for an owned HR job")
def list_job_applications_hr(
    job_id: UUID,
    stage: str | None = Query(default=None),
    search: str | None = Query(default=None),
    sort: str = Query(default="newest", pattern="^(newest|match_score)$"),
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    job = db.get(JobPosting, job_id)
    if job is None or job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found.")

    rows = db.execute(
        select(JobApplication)
        .where(JobApplication.job_id == job.id)
        .order_by(desc(JobApplication.applied_at))
    ).scalars().all()

    items = [_serialize_application(db, a, include_hr_notes=False) for a in rows]
    if stage:
        items = [i for i in items if i["status"] == stage]
    if search and search.strip():
        q = search.strip().lower()
        items = [
            i for i in items
            if q in i["candidate_name"].lower() or q in i["reference_id"].lower() or q in (i["candidate_email"] or "").lower()
        ]
    if sort == "match_score":
        items.sort(key=lambda i: (i["match_snapshot"].get("match_score") or 0), reverse=True)

    return {
        "job": {"id": str(job.id), "title": job.title, "company_name": job.company_name, "status": job.status},
        "stages": list(PIPELINE_STAGES),
        "total": len(items),
        "items": items,
    }


@router.get("/hr/applications/{application_id}", summary="Review one application with HR notes and history")
def get_application_hr(
    application_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    app_obj = db.get(JobApplication, application_id)
    if app_obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    job = db.get(JobPosting, app_obj.job_id)
    if job is None or job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this application.")
    return _serialize_application(db, app_obj, include_hr_notes=True)


@router.post("/hr/applications/{application_id}/status", summary="Move candidate to a new pipeline stage (audited)")
def transition_application_stage(
    application_id: UUID,
    payload: ChangeStageRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    app_obj = db.get(JobApplication, application_id)
    if app_obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    job = db.get(JobPosting, app_obj.job_id)
    if job is None or job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to update this application.")

    is_backward, err = validate_stage_transition(app_obj.status, payload.new_status, payload.reason)
    if err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)

    prev = app_obj.status
    app_obj.status = payload.new_status
    db.add(
        ApplicationStatusHistory(
            application_id=app_obj.id,
            previous_status=prev,
            new_status=payload.new_status,
            changed_by_id=current_user.id,
            reason=payload.reason.strip() if payload.reason else None,
            is_backward_move=is_backward,
        )
    )
    record_audit_event(
        db,
        event_type="application.stage_changed",
        user_id=current_user.id,
        resource="job_applications",
        status="success",
        details={
            "application_id": str(app_obj.id),
            "from": prev,
            "to": payload.new_status,
            "backward": is_backward,
        },
    )
    create_notification(
        db,
        user_id=app_obj.candidate_id,
        event_type="application.status_changed",
        title=f"Application Update: {job.title}",
        message=f"Your application ({app_obj.reference_id}) moved to {payload.new_status.replace('_', ' ').title()}.",
        action_url=f"/student/applications/{app_obj.id}",
    )
    db.commit()
    db.refresh(app_obj)
    return _serialize_application(db, app_obj, include_hr_notes=True)


@router.post("/hr/applications/{application_id}/notes", status_code=status.HTTP_201_CREATED, summary="Add internal HR review note")
def add_hr_note(
    application_id: UUID,
    payload: AddNoteRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    app_obj = db.get(JobApplication, application_id)
    if app_obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    job = db.get(JobPosting, app_obj.job_id)
    if job is None or job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")

    note = HRApplicationNote(
        application_id=app_obj.id,
        author_id=current_user.id,
        note_text=payload.note_text.strip(),
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return {"id": str(note.id), "note_text": note.note_text, "created_at": note.created_at.isoformat()}


@router.post("/hr/applications/{application_id}/link-assessment", summary="Link an existing Phase D assessment assignment")
def link_assessment(
    application_id: UUID,
    payload: LinkAssessmentRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    app_obj = db.get(JobApplication, application_id)
    if app_obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    job = db.get(JobPosting, app_obj.job_id)
    if job is None or job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
    assign = db.get(AssessmentAssignment, payload.assignment_id)
    if assign is None or assign.student_id != app_obj.candidate_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matching assessment assignment not found.")
    assmt = db.get(Assessment, assign.assessment_id)
    if assmt is None or assmt.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Assessment belongs to another recruiter.")

    app_obj.assessment_assignment_id = assign.id
    create_notification(
        db,
        user_id=app_obj.candidate_id,
        event_type="assessment.assigned",
        title=f"Assessment Assigned: {assmt.title}",
        message=f"You have a coding assessment for {job.title}.",
        action_url=f"/student/coding-assessments/{assign.id}",
    )
    db.commit()
    return _serialize_application(db, app_obj, include_hr_notes=True)


@router.post("/hr/applications/{application_id}/link-interview", summary="Link an existing Phase D scheduled interview")
def link_interview(
    application_id: UUID,
    payload: LinkInterviewRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    app_obj = db.get(JobApplication, application_id)
    if app_obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    job = db.get(JobPosting, app_obj.job_id)
    if job is None or job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
    iv = db.get(Interview, payload.interview_id)
    if iv is None or iv.recruiter_id != current_user.id or iv.candidate_id != app_obj.candidate_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matching interview not found.")

    app_obj.interview_id = iv.id
    create_notification(
        db,
        user_id=app_obj.candidate_id,
        event_type="interview.scheduled",
        title=f"Interview Scheduled: {job.title}",
        message=f"A {iv.interview_type} is scheduled for {iv.scheduled_at.strftime('%Y-%m-%d %H:%M UTC')}.",
        action_url=f"/student/interviews/{iv.id}/room",
    )
    db.commit()
    return _serialize_application(db, app_obj, include_hr_notes=True)
