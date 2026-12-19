"""Unified HR Candidate Assessment Report API (keeps every method's score SEPARATE)."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.dependencies import require_hr
from app.database.connections.postgres import get_db_session
from app.models.assessment import Assessment, AssessmentAssignment
from app.models.interview import Interview
from app.models.interview_report import CandidateAssessmentSummary, InterviewEvaluation
from app.models.user import User

router = APIRouter(prefix="/hr/candidates", tags=["HR Assessment Reports"])


@router.get("/{candidate_id}/assessment-report", summary="Unified multi-stage candidate report (separate scores, HR only)")
def get_candidate_assessment_report(
    candidate_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    candidate = db.get(User, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found.")

    # Latest coding assessment assigned by THIS recruiter
    assign_rows = db.execute(
        select(AssessmentAssignment, Assessment)
        .join(Assessment, AssessmentAssignment.assessment_id == Assessment.id)
        .where(
            AssessmentAssignment.student_id == candidate.id,
            Assessment.recruiter_id == current_user.id,
        )
        .order_by(desc(AssessmentAssignment.assigned_at))
    ).all()
    coding_summary = None
    if assign_rows:
        assign, assmt = assign_rows[0]
        sess = assign.session
        if sess and assmt.max_marks > 0:
            coding_summary = {
                "assessment_title": assmt.title,
                "status": sess.session_status,
                "marks_obtained": sess.total_marks_obtained,
                "max_marks": assmt.max_marks,
                "score_percent": round((sess.total_marks_obtained / assmt.max_marks) * 100.0, 1),
                "methodology": "Automated isolated test-case execution (separate from qualitative notes).",
            }

    # Latest interview conducted by THIS recruiter
    iv_row = db.execute(
        select(Interview)
        .where(Interview.candidate_id == candidate.id, Interview.recruiter_id == current_user.id)
        .order_by(desc(Interview.scheduled_at))
        .limit(1)
    ).scalar_one_or_none()
    interview_summary = None
    if iv_row:
        evals = db.execute(select(InterviewEvaluation).where(InterviewEvaluation.interview_id == iv_row.id)).scalars().all()
        tech_scores = [e.technical_score for e in evals if e.technical_score is not None]
        interview_summary = {
            "interview_id": str(iv_row.id),
            "interview_type": iv_row.interview_type,
            "status": iv_row.status,
            "technical_rubric_score": round(sum(tech_scores) / len(tech_scores), 1) if tech_scores else None,
            "methodology": "Content-only rubric evaluation anchored in transcript excerpts.",
        }

    return {
        "candidate_id": str(candidate.id),
        "candidate_name": candidate.full_name,
        "coding_assessment": coding_summary,
        "interview_assessment": interview_summary,
        "decision_disclaimer": (
            "Each assessment method is reported independently. VerityHire never blindly averages "
            "scores across methods or automatically makes hiring decisions."
        ),
    }


@router.get("/{candidate_id}/assessment-history", summary="List recruiter-scoped summary snapshots for candidate")
def get_candidate_assessment_history(
    candidate_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(CandidateAssessmentSummary)
        .where(
            CandidateAssessmentSummary.candidate_id == candidate_id,
            CandidateAssessmentSummary.recruiter_id == current_user.id,
        )
        .order_by(desc(CandidateAssessmentSummary.generated_at))
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "coding_score": r.coding_score,
            "interview_score": r.interview_score,
            "evidence_coverage_score": r.evidence_coverage_score,
            "manual_feedback": r.manual_feedback,
            "generated_at": r.generated_at.isoformat(),
        }
        for r in rows
    ]
