"""Skill Gap Intelligence & Proficiency Assessment endpoints."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.ai_engine.skill_relations import RELATED_SKILLS, get_verified_resources
from app.core.dependencies import require_student
from app.database.connections.postgres import get_db_session
from app.matching_engine.jd_parser import parse_job_description
from app.models.job import JobDescription
from app.models.resume_analysis import Analysis
from app.models.skill_gap import SkillGapAnalysis
from app.models.user import User
from app.services.skill_gap_service import (
    collect_user_evidence_map,
    estimate_proficiency,
    run_skill_gap_analysis,
)

router = APIRouter(prefix="/skills", tags=["Skills"])


class AnalyzeSkillGapsRequest(BaseModel):
    target_role: str = Field(min_length=2, max_length=200)
    analysis_id: str | None = None
    job_description_id: str | None = None
    job_description_text: str | None = Field(default=None, max_length=50000)


def _serialize_gap(gap: SkillGapAnalysis) -> dict[str, Any]:
    return {
        "id": str(gap.id),
        "target_role": gap.target_role,
        "job_description_id": str(gap.job_description_id) if gap.job_description_id else None,
        "analysis_id": str(gap.analysis_id) if gap.analysis_id else None,
        "required_skills": gap.required_skills,
        "demonstrated_skills": gap.demonstrated_skills,
        "partially_matched_skills": gap.partially_matched_skills,
        "missing_skills": gap.missing_skills,
        "additional_skills": gap.additional_skills,
        "summary_stats": gap.summary_stats,
        "created_at": gap.created_at.isoformat(),
    }


@router.post("/analyze-gaps", status_code=status.HTTP_201_CREATED, summary="Run skill gap analysis")
def analyze_gaps(
    payload: AnalyzeSkillGapsRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    analysis: Analysis | None = None
    jd: JobDescription | None = None

    if payload.analysis_id:
        try:
            aid = UUID(payload.analysis_id)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid analysis_id.")
        analysis = db.get(Analysis, aid)
        if analysis is None or analysis.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
        jd = db.get(JobDescription, analysis.job_description_id)
    elif payload.job_description_id:
        try:
            jid = UUID(payload.job_description_id)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid job_description_id.")
        jd = db.get(JobDescription, jid)
        if jd is None or jd.owner_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    elif payload.job_description_text and len(payload.job_description_text.strip()) >= 20:
        parsed = parse_job_description(payload.job_description_text, explicit_title=payload.target_role)
        jd = JobDescription(
            owner_id=current_user.id,
            title=payload.target_role.strip(),
            raw_description=payload.job_description_text.strip(),
            parsed_requirements=parsed,
        )
        db.add(jd)
        db.commit()
        db.refresh(jd)
    else:
        # Fallback to student's latest analysis if present
        analysis = db.execute(
            select(Analysis)
            .where(Analysis.user_id == current_user.id)
            .order_by(desc(Analysis.created_at))
            .limit(1)
        ).scalar_one_or_none()
        if analysis:
            jd = db.get(JobDescription, analysis.job_description_id)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide a job_description_text, job_description_id, or run a resume analysis first.",
            )

    gap = run_skill_gap_analysis(
        db,
        user_id=current_user.id,
        target_role=payload.target_role,
        job_description=jd,
        analysis=analysis,
    )
    return _serialize_gap(gap)


@router.get("/gap-analysis/{analysis_id}", summary="Get latest skill gap analysis by gap ID or Phase B analysis ID")
def get_gap_analysis(
    analysis_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    gap = db.get(SkillGapAnalysis, analysis_id)
    if gap is not None and gap.user_id == current_user.id:
        return _serialize_gap(gap)
    gap = db.execute(
        select(SkillGapAnalysis)
        .where(SkillGapAnalysis.analysis_id == analysis_id, SkillGapAnalysis.user_id == current_user.id)
        .order_by(desc(SkillGapAnalysis.created_at))
        .limit(1)
    ).scalar_one_or_none()
    if gap is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill gap analysis not found.")
    return _serialize_gap(gap)


@router.get("/my-skills", summary="List aggregated skills and evidence-based proficiency estimates")
def get_my_skills(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    evidence_map = collect_user_evidence_map(db, current_user.id)
    items = [
        {
            "skill_name": skill,
            "proficiency": estimate_proficiency(ev),
            "resume_status": ev["resume_status"],
            "github_repo_count": len(ev["github_repos"]),
            "project_url_count": len(ev["project_urls"]),
            "certificate_count": len(ev["certificates"]),
            "related_skills": list(RELATED_SKILLS.get(skill, ())),
        }
        for skill, ev in sorted(evidence_map.items())
    ]
    latest_gap = db.execute(
        select(SkillGapAnalysis)
        .where(SkillGapAnalysis.user_id == current_user.id)
        .order_by(desc(SkillGapAnalysis.created_at))
        .limit(1)
    ).scalar_one_or_none()
    return {
        "skills": items,
        "latest_gap_analysis": _serialize_gap(latest_gap) if latest_gap else None,
        "disclaimer": (
            "Proficiency levels are evidence-based AI estimates derived from available artifacts. "
            "They are NOT equivalent to formally proctored technical assessments."
        ),
    }


@router.get("/{skill_name}/details", summary="Inspect all evidence and resources for a specific skill")
def get_skill_details(
    skill_name: str,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    evidence_map = collect_user_evidence_map(db, current_user.id)
    matched_key = next((k for k in evidence_map if k.lower() == skill_name.strip().lower()), None)
    ev = evidence_map.get(matched_key) if matched_key else None
    canonical = matched_key or skill_name.strip()
    return {
        "skill_name": canonical,
        "proficiency": estimate_proficiency(ev),
        "evidence": ev
        or {
            "skill_name": canonical,
            "resume_status": "not_found",
            "resume_evidence": None,
            "github_repos": [],
            "project_urls": [],
            "certificates": [],
        },
        "related_skills": list(RELATED_SKILLS.get(canonical, ())),
        "resources": get_verified_resources(canonical),
    }
