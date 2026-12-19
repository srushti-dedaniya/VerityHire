"""Student analysis, improvement suggestions, history, and downloadable PDF report APIs."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.ai_engine.resume_improvement import generate_improvement_suggestions
from app.core.dependencies import get_current_user, require_student
from app.core.rate_limit import rate_limit_scope
from app.database.connections.postgres import get_db_session
from app.matching_engine.jd_parser import parse_job_description
from app.models.job import JobDescription
from app.models.resume import Resume
from app.models.resume_analysis import Analysis
from app.models.user import User
from app.schemas.resume_intelligence import StudentAnalysisRequest, SuggestionDecisionRequest
from app.services.analysis_service import (
    _reconstruct_quality_analysis,
    run_resume_jd_analysis,
    serialize_analysis_detail,
)
from app.services.report_service import generate_analysis_pdf

router = APIRouter(prefix="/analysis", tags=["Analysis"])


@router.post(
    "/student",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_scope("ai_analysis", max_requests=20, window_seconds=60))],
    summary="Run explainable AI resume analysis against a target JD",
)
def analyze_student_resume(
    payload: StudentAnalysisRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    try:
        resume_uuid = UUID(payload.resume_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid resume_id.")

    resume = db.get(Resume, resume_uuid)
    if resume is None or resume.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    jd: JobDescription | None = None
    if payload.job_description_id:
        try:
            jd_uuid = UUID(payload.job_description_id)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid job_description_id.")
        jd = db.get(JobDescription, jd_uuid)
        if jd is None or jd.owner_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    elif payload.job_description_text and len(payload.job_description_text.strip()) >= 20:
        parsed_jd = parse_job_description(payload.job_description_text, explicit_title=payload.job_title)
        jd = JobDescription(
            owner_id=current_user.id,
            title=parsed_jd["job_title"],
            raw_description=payload.job_description_text.strip(),
            parsed_requirements=parsed_jd,
        )
        db.add(jd)
        db.commit()
        db.refresh(jd)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either a job_description_id or job_description_text (at least 20 characters).",
        )

    analysis = run_resume_jd_analysis(
        db,
        resume=resume,
        job_description=jd,
        owner_user_id=current_user.id,
    )
    return serialize_analysis_detail(analysis, resume, jd)


@router.get("/student/history", summary="List previous analyses for the authenticated student")
def get_student_history(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(Analysis, Resume, JobDescription)
        .join(Resume, Analysis.resume_id == Resume.id)
        .join(JobDescription, Analysis.job_description_id == JobDescription.id)
        .where(Analysis.user_id == current_user.id)
        .order_by(desc(Analysis.created_at))
    ).all()

    return [
        {
            "id": str(analysis.id),
            "resume_id": str(resume.id),
            "resume_filename": resume.original_filename,
            "job_title": jd.title,
            "match_score": analysis.match_score,
            "resume_quality_score": analysis.resume_quality_score,
            "evidence_coverage_score": analysis.evidence_coverage_score,
            "processing_status": analysis.processing_status,
            "model_version": analysis.model_version,
            "created_at": analysis.created_at.isoformat(),
        }
        for analysis, resume, jd in rows
    ]


@router.get("/{analysis_id}", summary="Get full explainable analysis details (owner only)")
def get_analysis_detail(
    analysis_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    analysis = db.get(Analysis, analysis_id)
    if analysis is None or analysis.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    resume = db.get(Resume, analysis.resume_id)
    jd = db.get(JobDescription, analysis.job_description_id)
    if resume is None or jd is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated records not found.")
    return serialize_analysis_detail(analysis, resume, jd)


@router.post("/{analysis_id}/improve", summary="Regenerate grounded improvement suggestions")
def regenerate_improvements(
    analysis_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    analysis = db.get(Analysis, analysis_id)
    if analysis is None or analysis.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    resume = db.get(Resume, analysis.resume_id)
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    quality = _reconstruct_quality_analysis(resume)
    ev_list = [
        {
            "skill_name": ev.skill_name,
            "requirement_type": ev.requirement_type,
            "match_status": ev.match_status,
        }
        for ev in analysis.skill_evidence
    ]
    suggestions = generate_improvement_suggestions(resume.parsed_data or {}, ev_list, quality)
    analysis.recommendations = suggestions
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return {"analysis_id": str(analysis.id), "recommendations": suggestions}


@router.patch(
    "/{analysis_id}/suggestions/{suggestion_id}",
    summary="Accept or reject a specific resume improvement suggestion",
)
def update_suggestion_decision(
    analysis_id: UUID,
    suggestion_id: str,
    payload: SuggestionDecisionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    analysis = db.get(Analysis, analysis_id)
    if analysis is None or analysis.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")

    updated = False
    next_recs: list[dict[str, Any]] = []
    for item in analysis.recommendations or []:
        copy = dict(item)
        if copy.get("id") == suggestion_id:
            copy["status"] = payload.decision
            updated = True
        next_recs.append(copy)

    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Suggestion not found.")

    analysis.recommendations = next_recs
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return {"analysis_id": str(analysis.id), "recommendations": next_recs}


@router.get("/{analysis_id}/report", summary="Download PDF analysis report (owner only)")
def download_analysis_report(
    analysis_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> Response:
    analysis = db.get(Analysis, analysis_id)
    if analysis is None or analysis.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    resume = db.get(Resume, analysis.resume_id)
    jd = db.get(JobDescription, analysis.job_description_id)
    if resume is None or jd is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated records not found.")

    detail = serialize_analysis_detail(analysis, resume, jd)
    pdf_bytes = generate_analysis_pdf(
        title="Resume Intelligence Report",
        candidate_name=detail["candidate_name"],
        job_title=detail["job_title"],
        match_score=detail["match_score"],
        quality_score=detail["resume_quality_score"],
        evidence_score=detail["evidence_coverage_score"],
        model_version=detail["model_version"],
        dimensions=(detail["score_breakdown"] or {}).get("dimensions", {}),
        skill_evidence=detail["skill_evidence"],
        strengths=detail["strengths"],
        weaknesses=detail["weaknesses"],
        issues=detail["issues"],
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="verityhire-report-{str(analysis.id)[:8]}.pdf"'},
    )
