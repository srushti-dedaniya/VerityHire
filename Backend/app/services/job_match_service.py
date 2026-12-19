"""Reuses Phase B/C engines to compute transparent student-to-job match previews."""

from typing import Any
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.ai_engine.skill_taxonomy import find_skill_mentions_in_text, flatten_skills
from app.models.job_posting import JobPosting
from app.models.resume import Resume
from app.services.skill_gap_service import collect_user_evidence_map


def compute_job_match_preview(
    db: Session,
    *,
    student_id: UUID,
    job: JobPosting,
) -> dict[str, Any]:
    """Compute a transparent, non-binding match indicator for Student Job Discovery."""
    evidence_map = collect_user_evidence_map(db, student_id)
    req_skills = list(dict.fromkeys(job.required_skills or []))
    pref_skills = [s for s in dict.fromkeys(job.preferred_skills or []) if s not in req_skills]

    matched_req: list[str] = []
    missing_req: list[str] = []
    for s in req_skills:
        if s in evidence_map:
            matched_req.append(s)
        else:
            missing_req.append(s)

    matched_pref = [s for s in pref_skills if s in evidence_map]
    missing_pref = [s for s in pref_skills if s not in evidence_map]

    total_w = len(req_skills) * 1.0 + len(pref_skills) * 0.5
    earned_w = len(matched_req) * 1.0 + len(matched_pref) * 0.5
    skill_score = round((earned_w / total_w) * 100.0, 1) if total_w > 0 else None

    latest_resume = db.execute(
        select(Resume)
        .where(Resume.user_id == student_id, Resume.parsing_status.in_(["parsed", "ocr_required"]))
        .order_by(desc(Resume.created_at))
        .limit(1)
    ).scalar_one_or_none()

    evidence_backed = [
        s for s in matched_req if evidence_map[s].get("resume_status") == "supported"
        or evidence_map[s].get("github_repos")
        or evidence_map[s].get("project_urls")
    ]

    return {
        "has_resume": latest_resume is not None,
        "match_indicator_percent": skill_score,
        "matched_required_skills": matched_req,
        "missing_required_skills": missing_req,
        "matched_preferred_skills": matched_pref,
        "missing_preferred_skills": missing_pref,
        "evidence_backed_skills": evidence_backed,
        "disclaimer": (
            "Transparent skill-alignment indicator based on available resume and shared evidence. "
            "It is NOT a selection guarantee or automatic filter."
        ),
    }
