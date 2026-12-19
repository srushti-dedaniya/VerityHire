"""Skill Gap Intelligence & Evidence-Based Proficiency Assessment engine."""

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai_engine.skill_relations import RELATED_SKILLS, get_verified_resources
from app.ai_engine.skill_taxonomy import find_skill_mentions_in_text, flatten_skills
from app.models.github_evidence import VerifiedRepository
from app.models.job import JobDescription
from app.models.project_certificate_evidence import CertificateEvidence, ProjectEvidence
from app.models.resume import Resume
from app.models.resume_analysis import Analysis
from app.models.skill_gap import SkillGapAnalysis


def collect_user_evidence_map(db: Session, user_id: UUID) -> dict[str, dict[str, Any]]:
    """Aggregate resume, GitHub, project URL, and certificate evidence per skill."""
    skill_map: dict[str, dict[str, Any]] = {}

    def ensure(skill: str) -> dict[str, Any]:
        return skill_map.setdefault(
            skill,
            {
                "skill_name": skill,
                "resume_status": "not_found",
                "resume_evidence": None,
                "github_repos": [],
                "project_urls": [],
                "certificates": [],
            },
        )

    # Latest parsed resume skills
    latest_resume = db.execute(
        select(Resume)
        .where(Resume.user_id == user_id, Resume.parsing_status.in_(["parsed", "ocr_required"]))
        .order_by(Resume.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    if latest_resume and latest_resume.parsed_data:
        sections = latest_resume.parsed_data.get("sections", {})
        demo_text = "\n".join(
            sections.get(s, "") for s in ("experience", "projects", "achievements", "summary")
        )
        for skill in flatten_skills(latest_resume.parsed_data.get("skills", {})):
            entry = ensure(skill)
            mentions = find_skill_mentions_in_text(skill, demo_text)
            if mentions:
                entry["resume_status"] = "supported"
                entry["resume_evidence"] = entry["resume_evidence"] or mentions[0][:280]
            elif entry["resume_status"] == "not_found":
                entry["resume_status"] = "mentioned"

    # Enrich from latest analysis skill evidence (supported vs mentioned)
    latest_analysis = db.execute(
        select(Analysis)
        .where(Analysis.user_id == user_id)
        .order_by(Analysis.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    if latest_analysis:
        for ev in latest_analysis.skill_evidence:
            if ev.match_status != "not_found":
                entry = ensure(ev.skill_name)
                if ev.match_status == "supported":
                    entry["resume_status"] = "supported"
                entry["resume_evidence"] = ev.evidence_text

    # GitHub repositories evidence
    repos = db.execute(
        select(VerifiedRepository).where(VerifiedRepository.user_id == user_id)
    ).scalars().all()
    for repo in repos:
        for tech in repo.detected_technologies or []:
            ensure(tech)["github_repos"].append({
                "id": str(repo.id),
                "name": repo.repository_name,
                "url": repo.repository_url,
                "status": repo.verification_status,
            })

    # Project URL evidence
    projects = db.execute(
        select(ProjectEvidence).where(ProjectEvidence.user_id == user_id)
    ).scalars().all()
    for proj in projects:
        extracted = proj.extracted_information or {}
        for tech in extracted.get("detected_technologies", []):
            ensure(tech)["project_urls"].append({
                "id": str(proj.id),
                "title": proj.project_title or proj.project_url,
                "url": proj.project_url,
                "status": proj.verification_status,
            })

    # Certificate evidence
    certs = db.execute(
        select(CertificateEvidence).where(CertificateEvidence.user_id == user_id)
    ).scalars().all()
    for cert in certs:
        for tech in cert.related_skills or []:
            ensure(tech)["certificates"].append({
                "id": str(cert.id),
                "name": cert.certificate_name,
                "issuer": cert.issuer,
                "status": cert.verification_status,
            })

    return skill_map


def estimate_proficiency(evidence: dict[str, Any] | None) -> dict[str, Any]:
    """Conservative, evidence-based AI proficiency estimate (never conflated with formal tests)."""
    if not evidence:
        return {
            "level": "Not Enough Evidence",
            "confidence": 0.0,
            "reasoning": "No resume, repository, project, or certificate evidence found for this skill.",
            "source_count": 0,
            "missing_information": "Add project usage context or link a supporting GitHub repository.",
        }

    sources = 0
    reasons: list[str] = []
    if evidence.get("resume_status") == "supported":
        sources += 1
        reasons.append("Described in resume project/experience text.")
    elif evidence.get("resume_status") == "mentioned":
        reasons.append("Mentioned in resume without detailed usage context.")
    if evidence.get("github_repos"):
        sources += 1
        reasons.append(f"Detected in {len(evidence['github_repos'])} analyzed GitHub repository/ies.")
    if evidence.get("project_urls"):
        sources += 1
        reasons.append(f"Referenced on {len(evidence['project_urls'])} reachable project URL(s).")
    if evidence.get("certificates"):
        sources += 1
        reasons.append(f"Associated with {len(evidence['certificates'])} uploaded certificate(s).")

    if sources >= 3:
        level = "Strongly Demonstrated"
        confidence = 0.85
        missing = "External ownership and live problem-solving still require assessment/interview."
    elif sources == 2:
        level = "Intermediate"
        confidence = 0.70
        missing = "Add live deployment or additional documented project details to strengthen evidence."
    elif sources == 1:
        level = "Beginner"
        confidence = 0.55
        missing = "Supported by a single source; attach another source or complete a practical assessment."
    else:
        level = "Not Enough Evidence"
        confidence = 0.30
        missing = "Only listed as a bare mention — describe how you applied it in a project."

    return {
        "level": level,
        "confidence": confidence,
        "reasoning": " ".join(reasons),
        "source_count": sources,
        "missing_information": missing,
    }


def run_skill_gap_analysis(
    db: Session,
    *,
    user_id: UUID,
    target_role: str,
    job_description: JobDescription | None,
    analysis: Analysis | None,
) -> SkillGapAnalysis:
    """Categorize skills into the 7 transparent Skill Gap buckets and persist result."""
    evidence_map = collect_user_evidence_map(db, user_id)
    parsed_jd = (job_description.parsed_requirements if job_description else None) or {}

    jd_skills: list[tuple[str, str]] = []
    seen_jd: set[str] = set()
    for priority, key in (
        ("mandatory", "required_skills"),
        ("preferred", "preferred_skills"),
        ("optional", "optional_skills"),
    ):
        for s in parsed_jd.get(key, []):
            if s not in seen_jd:
                seen_jd.add(s)
                jd_skills.append((s, priority))

    required_out: list[dict[str, Any]] = []
    demonstrated: list[dict[str, Any]] = []
    partially_matched: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []

    for skill, priority in jd_skills:
        ev = evidence_map.get(skill)
        prof = estimate_proficiency(ev)
        has_external = bool(ev and (ev.get("github_repos") or ev.get("project_urls") or ev.get("certificates")))
        resume_status = ev["resume_status"] if ev else "not_found"

        if prof["source_count"] >= 2:
            category = "Strong Skills"
            next_action = "Ready to highlight in interviews; keep project documentation current."
        elif prof["source_count"] == 1:
            category = "Demonstrated Skills"
            next_action = "Add a second independent source (e.g., GitHub repo or live project URL)."
        elif resume_status == "mentioned":
            category = "Mentioned but Not Demonstrated"
            next_action = "Add concrete project/experience usage context or link a repository."
        else:
            related_owned = [rel for rel in RELATED_SKILLS.get(skill, ()) if rel in evidence_map]
            if related_owned:
                category = "Partially Matched Skills"
                next_action = f"Build on related skill(s) ({', '.join(related_owned[:2])}) with focused {skill} practice."
            elif priority == "mandatory":
                category = "Missing Mandatory Skills"
                next_action = f"Prioritize learning {skill} and building a small practical project."
            else:
                category = "Missing Preferred Skills"
                next_action = f"Consider adding {skill} after covering mandatory requirements."

        item = {
            "skill_name": skill,
            "requirement_type": priority,
            "category": category,
            "proficiency": prof,
            "resume_status": resume_status,
            "resume_evidence": ev.get("resume_evidence") if ev else None,
            "external_verification_status": (
                "multiple_sources" if has_external and resume_status == "supported"
                else "external_evidence_found" if has_external
                else "pending_external" if resume_status != "not_found"
                else "not_found"
            ),
            "related_skills_owned": [r for r in RELATED_SKILLS.get(skill, ()) if r in evidence_map],
            "next_action": next_action,
            "resources": get_verified_resources(skill),
        }
        required_out.append(item)

        if category in ("Strong Skills", "Demonstrated Skills"):
            demonstrated.append(item)
        elif category in ("Mentioned but Not Demonstrated", "Partially Matched Skills"):
            partially_matched.append(item)
        else:
            missing.append(item)

    additional = [
        {
            "skill_name": skill,
            "category": "Additional Skills",
            "proficiency": estimate_proficiency(ev),
            "resume_status": ev["resume_status"],
        }
        for skill, ev in evidence_map.items()
        if skill not in seen_jd
    ][:25]

    stats = {
        "total_required": len(required_out),
        "strong_count": sum(1 for x in required_out if x["category"] == "Strong Skills"),
        "demonstrated_count": sum(1 for x in required_out if x["category"] == "Demonstrated Skills"),
        "mentioned_only_count": sum(1 for x in required_out if x["category"] == "Mentioned but Not Demonstrated"),
        "partial_count": sum(1 for x in required_out if x["category"] == "Partially Matched Skills"),
        "missing_mandatory_count": sum(1 for x in required_out if x["category"] == "Missing Mandatory Skills"),
        "missing_preferred_count": sum(1 for x in required_out if x["category"] == "Missing Preferred Skills"),
        "external_evidence_count": sum(
            1 for x in required_out if x["external_verification_status"] in ("multiple_sources", "external_evidence_found")
        ),
        "additional_count": len(additional),
    }

    record = SkillGapAnalysis(
        user_id=user_id,
        job_description_id=job_description.id if job_description else None,
        analysis_id=analysis.id if analysis else None,
        target_role=target_role.strip(),
        required_skills=required_out,
        demonstrated_skills=demonstrated,
        partially_matched_skills=partially_matched,
        missing_skills=missing,
        additional_skills=additional,
        summary_stats=stats,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
