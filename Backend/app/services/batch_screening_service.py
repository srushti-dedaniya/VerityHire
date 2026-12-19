"""HR batch screening orchestration service (BackgroundTasks-friendly & DB-backed)."""

import logging
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models.batch_screening import BatchScreening
from app.models.candidate_match import CandidateAnalysis
from app.models.job import JobDescription
from app.models.resume import Resume
from app.models.resume_analysis import Analysis
from app.services.analysis_service import run_resume_jd_analysis

logger = logging.getLogger(__name__)


def process_batch_screening(batch_id: UUID, session_factory: sessionmaker[Session]) -> None:
    """Process all pending candidate resumes inside a batch against the batch JD.

    Uses its own SQLAlchemy session so it runs safely inside FastAPI BackgroundTasks
    or a future Celery worker without sharing the HTTP request session.
    """
    db = session_factory()
    try:
        batch = db.get(BatchScreening, batch_id)
        if batch is None:
            return
        jd = db.get(JobDescription, batch.job_description_id)
        if jd is None:
            batch.status = "failed"
            db.commit()
            return

        batch.status = "processing"
        db.commit()

        candidates = db.execute(
            select(CandidateAnalysis).where(CandidateAnalysis.batch_id == batch.id)
        ).scalars().all()

        processed = 0
        failed = 0
        for cand in candidates:
            if cand.processing_status == "completed" and cand.analysis_id is not None:
                processed += 1
                continue
            resume = db.get(Resume, cand.resume_id)
            if resume is None or resume.parsing_status == "failed":
                cand.processing_status = "failed"
                cand.error_message = resume.parsing_error if resume else "Resume record missing."
                failed += 1
                db.add(cand)
                db.commit()
                continue

            try:
                analysis = run_resume_jd_analysis(
                    db,
                    resume=resume,
                    job_description=jd,
                    owner_user_id=batch.recruiter_id,
                )
                cand.analysis_id = analysis.id
                cand.processing_status = analysis.processing_status
                cand.error_message = None
                parsed_personal = (resume.parsed_data or {}).get("personal_info", {})
                if parsed_personal.get("full_name"):
                    cand.candidate_name = str(parsed_personal["full_name"])[:200]
                if parsed_personal.get("email"):
                    cand.candidate_email = str(parsed_personal["email"])[:255]
                processed += 1
            except Exception as exc:
                logger.warning("Batch %s candidate %s failed: %s", batch.id, cand.id, exc)
                cand.processing_status = "failed"
                cand.error_message = f"Analysis failed: {type(exc).__name__}"
                failed += 1

            batch.processed_resumes = processed
            batch.failed_resumes = failed
            db.add(cand)
            db.add(batch)
            db.commit()

        batch.processed_resumes = processed
        batch.failed_resumes = failed
        batch.total_resumes = len(candidates)
        batch.status = "completed" if failed < len(candidates) or not candidates else "completed_with_errors"
        db.add(batch)
        db.commit()
    finally:
        db.close()


def build_candidate_summary_row(cand: CandidateAnalysis, analysis: Analysis | None) -> dict[str, Any]:
    """Build ranking table summary row for a candidate inside a batch."""
    if analysis is None:
        return {
            "candidate_id": str(cand.id),
            "resume_id": str(cand.resume_id),
            "analysis_id": None,
            "candidate_name": cand.candidate_name,
            "candidate_email": cand.candidate_email,
            "processing_status": cand.processing_status,
            "error_message": cand.error_message,
            "match_score": 0.0,
            "resume_quality_score": 0.0,
            "evidence_coverage_score": 0.0,
            "skills_score": None,
            "experience_score": None,
            "projects_score": None,
            "education_score": None,
            "semantic_score": None,
            "mandatory_matched": 0,
            "mandatory_total": 0,
            "matched_skills": [],
            "missing_skills": [],
            "missing_mandatory_skills": [],
        }

    dims = (analysis.score_breakdown or {}).get("dimensions", {})
    mand_cov = (analysis.score_breakdown or {}).get("mandatory_coverage", {})
    matched_skills = [
        ev.skill_name
        for ev in analysis.skill_evidence
        if ev.match_status in ("supported", "mentioned", "external_verification_pending")
    ]
    missing_skills = [ev.skill_name for ev in analysis.skill_evidence if ev.match_status == "not_found"]
    missing_mandatory = [
        ev.skill_name
        for ev in analysis.skill_evidence
        if ev.requirement_type == "mandatory" and ev.match_status == "not_found"
    ]

    return {
        "candidate_id": str(cand.id),
        "resume_id": str(cand.resume_id),
        "analysis_id": str(analysis.id),
        "candidate_name": cand.candidate_name,
        "candidate_email": cand.candidate_email,
        "processing_status": cand.processing_status,
        "error_message": cand.error_message,
        "match_score": analysis.match_score,
        "resume_quality_score": analysis.resume_quality_score,
        "evidence_coverage_score": analysis.evidence_coverage_score,
        "skills_score": (dims.get("skills") or {}).get("score"),
        "experience_score": (dims.get("experience") or {}).get("score"),
        "projects_score": (dims.get("projects") or {}).get("score"),
        "education_score": (dims.get("education") or {}).get("score"),
        "semantic_score": (dims.get("semantic") or {}).get("score"),
        "mandatory_matched": mand_cov.get("matched", 0),
        "mandatory_total": mand_cov.get("total", 0),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "missing_mandatory_skills": missing_mandatory,
    }
