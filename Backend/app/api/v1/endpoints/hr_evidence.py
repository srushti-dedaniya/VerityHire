"""Consent-scoped HR Candidate Evidence endpoint.

PRIVACY:
- HR may inspect ONLY candidates inside their own screening batches.
- External GitHub/project/certificate evidence is returned ONLY when shared_with_hr=True.
- Private learning roadmaps, personal notes, and private repos are NEVER exposed.
"""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import require_hr
from app.database.connections.postgres import get_db_session
from app.models.batch_screening import BatchScreening
from app.models.candidate_match import CandidateAnalysis
from app.models.github_evidence import VerifiedRepository
from app.models.project_certificate_evidence import CertificateEvidence, ProjectEvidence
from app.models.resume_analysis import Analysis
from app.models.user import User

router = APIRouter(prefix="/hr", tags=["HR Evidence"])


@router.get("/candidates/{candidate_id}/evidence", summary="Return job-relevant and candidate-shared evidence for HR review")
def get_hr_candidate_evidence(
    candidate_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    cand = db.get(CandidateAnalysis, candidate_id)
    if cand is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found.")
    batch = db.get(BatchScreening, cand.batch_id)
    if batch is None or batch.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this candidate.")

    analysis = db.get(Analysis, cand.analysis_id) if cand.analysis_id else None
    declared_skills: list[str] = []
    supported_skills: list[dict[str, Any]] = []
    missing_skills: list[dict[str, Any]] = []
    if analysis:
        for ev in analysis.skill_evidence:
            if ev.match_status == "supported":
                supported_skills.append({
                    "skill_name": ev.skill_name,
                    "section": ev.resume_section,
                    "evidence_text": ev.evidence_text,
                    "confidence": ev.confidence,
                })
            elif ev.match_status in ("mentioned", "external_verification_pending"):
                declared_skills.append(ev.skill_name)
            else:
                missing_skills.append({
                    "skill_name": ev.skill_name,
                    "requirement_type": ev.requirement_type,
                })

    # Match external shared evidence ONLY if candidate email matches a registered Student user
    github_shared: list[dict[str, Any]] = []
    projects_shared: list[dict[str, Any]] = []
    certs_shared: list[dict[str, Any]] = []
    if cand.candidate_email:
        student = db.execute(
            select(User).where(User.email == cand.candidate_email.strip().lower())
        ).scalar_one_or_none()
        if student is not None:
            repos = db.execute(
                select(VerifiedRepository).where(
                    VerifiedRepository.user_id == student.id,
                    VerifiedRepository.shared_with_hr.is_(True),
                    VerifiedRepository.is_private.is_(False),
                )
            ).scalars().all()
            github_shared = [
                {
                    "repository_name": r.repository_name,
                    "repository_url": r.repository_url,
                    "detected_technologies": r.detected_technologies,
                    "verification_status": r.verification_status,
                }
                for r in repos
            ]

            projs = db.execute(
                select(ProjectEvidence).where(
                    ProjectEvidence.user_id == student.id,
                    ProjectEvidence.shared_with_hr.is_(True),
                )
            ).scalars().all()
            projects_shared = [
                {
                    "project_title": p.project_title,
                    "project_url": p.project_url,
                    "verification_status": p.verification_status,
                }
                for p in projs
            ]

            certs = db.execute(
                select(CertificateEvidence).where(
                    CertificateEvidence.user_id == student.id,
                    CertificateEvidence.shared_with_hr.is_(True),
                )
            ).scalars().all()
            certs_shared = [
                {
                    "certificate_name": c.certificate_name,
                    "issuer": c.issuer,
                    "verification_status": c.verification_status,
                }
                for c in certs
            ]

    return {
        "candidate_id": str(cand.id),
        "candidate_name": cand.candidate_name,
        "resume_supported_skills": supported_skills,
        "declared_skills_only": declared_skills,
        "missing_skills": missing_skills,
        "shared_github_evidence": github_shared,
        "shared_project_evidence": projects_shared,
        "shared_certificate_evidence": certs_shared,
        "privacy_note": (
            "Only resume-extracted skills and external evidence explicitly shared by the candidate "
            "are displayed. Private repositories, learning roadmaps, and personal notes are excluded."
        ),
    }
