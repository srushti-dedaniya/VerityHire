"""Configurable Recruitment Platform Registry, Explainable Recommender & Formatter.

Strictly honest capability flags:
- Does NOT fabricate API endpoints, audience counts, pricing, or hiring success rates.
- LinkedIn / Indeed / Internshala / Unstop / Naukri / Wellfound / Foundit / Apna all clearly
  report their actual official employer posting links and partner-API eligibility rules.
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job_distribution import RecruitmentPlatform

DEFAULT_PLATFORMS: list[dict[str, Any]] = [
    {
        "slug": "verityhire",
        "name": "VerityHire",
        "official_posting_url": "/student/jobs",
        "target_audience": "Students, graduates, and candidates using VerityHire",
        "suitable_job_types": ["internship", "full_time", "part_time", "contract"],
        "suitable_experience_levels": ["entry", "mid", "senior"],
        "publishing_method": "direct_api",
        "supports_oauth": False,
        "supports_direct_api": True,
        "supports_updates": True,
        "supports_close": True,
        "api_eligibility_note": "Native VerityHire platform — publishes immediately to Student Job Discovery.",
        "char_limit_description": 50000,
    },
    {
        "slug": "linkedin",
        "name": "LinkedIn",
        "official_posting_url": "https://www.linkedin.com/talent/post-a-job",
        "target_audience": "Broad professional network, graduates, mid-to-senior engineers",
        "suitable_job_types": ["full_time", "internship", "contract", "part_time"],
        "suitable_experience_levels": ["entry", "mid", "senior"],
        "publishing_method": "manual_assisted",
        "supports_oauth": False,
        "supports_direct_api": False,
        "supports_updates": False,
        "supports_close": False,
        "api_eligibility_note": (
            "Direct Job Posting API requires LinkedIn Talent Solutions partner approval. "
            "Until partner credentials are configured, VerityHire provides guided manual publishing."
        ),
        "char_limit_description": 20000,
    },
    {
        "slug": "internshala",
        "name": "Internshala",
        "official_posting_url": "https://internshala.com/employer/post_internship",
        "target_audience": "College students and early-career interns across India",
        "suitable_job_types": ["internship", "full_time", "part_time"],
        "suitable_experience_levels": ["entry"],
        "publishing_method": "manual_assisted",
        "supports_oauth": False,
        "supports_direct_api": False,
        "supports_updates": False,
        "supports_close": False,
        "api_eligibility_note": (
            "No public self-serve job-posting API is available. Use guided assisted publishing "
            "with one-click copy and official employer link."
        ),
        "char_limit_description": 10000,
    },
    {
        "slug": "unstop",
        "name": "Unstop",
        "official_posting_url": "https://unstop.com/host-opportunity",
        "target_audience": "University talent, hackathon participants, and fresh graduates",
        "suitable_job_types": ["internship", "full_time"],
        "suitable_experience_levels": ["entry"],
        "publishing_method": "manual_assisted",
        "supports_oauth": False,
        "supports_direct_api": False,
        "supports_updates": False,
        "supports_close": False,
        "api_eligibility_note": (
            "Direct publishing requires private organizer partnership. Guided manual publishing "
            "is supported via the official employer page."
        ),
        "char_limit_description": 15000,
    },
    {
        "slug": "indeed",
        "name": "Indeed",
        "official_posting_url": "https://employers.indeed.com/",
        "target_audience": "High-volume job seekers across entry, mid, and senior roles",
        "suitable_job_types": ["full_time", "part_time", "contract", "internship"],
        "suitable_experience_levels": ["entry", "mid", "senior"],
        "publishing_method": "manual_assisted",
        "supports_oauth": False,
        "supports_direct_api": False,
        "supports_updates": False,
        "supports_close": False,
        "api_eligibility_note": (
            "Indeed Job Sync API requires approved partner access and credentials. "
            "Assisted manual publishing is provided until configured."
        ),
        "char_limit_description": 20000,
    },
    {
        "slug": "naukri",
        "name": "Naukri",
        "official_posting_url": "https://recruit.naukri.com/",
        "target_audience": "Experienced professionals and graduate job seekers across India",
        "suitable_job_types": ["full_time", "contract"],
        "suitable_experience_levels": ["entry", "mid", "senior"],
        "publishing_method": "manual_assisted",
        "supports_oauth": False,
        "supports_direct_api": False,
        "supports_updates": False,
        "supports_close": False,
        "api_eligibility_note": (
            "No open self-serve API; requires recruiter account login on Naukri's official portal."
        ),
        "char_limit_description": 15000,
    },
    {
        "slug": "wellfound",
        "name": "Wellfound",
        "official_posting_url": "https://wellfound.com/recruit",
        "target_audience": "Startup-oriented engineers, designers, and early-team builders",
        "suitable_job_types": ["full_time", "internship", "contract"],
        "suitable_experience_levels": ["entry", "mid", "senior"],
        "publishing_method": "manual_assisted",
        "supports_oauth": False,
        "supports_direct_api": False,
        "supports_updates": False,
        "supports_close": False,
        "api_eligibility_note": "Manual assisted publishing via Wellfound's official recruiter portal.",
        "char_limit_description": 15000,
    },
    {
        "slug": "foundit",
        "name": "Foundit",
        "official_posting_url": "https://recruiter.foundit.in/",
        "target_audience": "Mid-to-senior technical and corporate professionals",
        "suitable_job_types": ["full_time", "contract"],
        "suitable_experience_levels": ["mid", "senior"],
        "publishing_method": "manual_assisted",
        "supports_oauth": False,
        "supports_direct_api": False,
        "supports_updates": False,
        "supports_close": False,
        "api_eligibility_note": "Manual assisted publishing via Foundit's official recruiter portal.",
        "char_limit_description": 15000,
    },
    {
        "slug": "apna",
        "name": "Apna",
        "official_posting_url": "https://employer.apna.co/",
        "target_audience": "Early-career, operations, and regional talent pools",
        "suitable_job_types": ["full_time", "part_time", "internship"],
        "suitable_experience_levels": ["entry"],
        "publishing_method": "manual_assisted",
        "supports_oauth": False,
        "supports_direct_api": False,
        "supports_updates": False,
        "supports_close": False,
        "api_eligibility_note": "Manual assisted publishing via Apna's official employer portal.",
        "char_limit_description": 10000,
    },
]


def ensure_platform_registry(db: Session) -> list[RecruitmentPlatform]:
    """Idempotently seed default recruitment platforms without deleting customizations."""
    existing_slugs = set(db.execute(select(RecruitmentPlatform.slug)).scalars().all())
    added = False
    for entry in DEFAULT_PLATFORMS:
        if entry["slug"] not in existing_slugs:
            db.add(RecruitmentPlatform(**entry))
            added = True
    if added:
        db.commit()
    return list(
        db.execute(
            select(RecruitmentPlatform).where(RecruitmentPlatform.is_active.is_(True))
        ).scalars().all()
    )


def recommend_platforms(
    db: Session,
    *,
    title: str,
    employment_type: str,
    experience_level: str,
    skills: list[str],
    work_mode: str = "hybrid",
    location: str = "",
) -> list[dict[str, Any]]:
    """Compute explainable platform recommendations based on 5 transparent fit factors.

    Never fabricates audience sizes, pricing, or hiring-success guarantees.
    """
    platforms = ensure_platform_registry(db)
    low_title = title.lower()
    low_skills = " ".join(s.lower() for s in skills)
    is_tech = any(
        w in low_title or w in low_skills
        for w in ("developer", "engineer", "react", "python", "sql", "frontend", "backend", "data", "software")
    )
    is_startup_hint = any(w in low_title for w in ("full-stack", "fullstack", "product", "founding", "startup"))

    recommendations: list[dict[str, Any]] = []
    for p in platforms:
        if p.slug == "verityhire":
            factors = {
                "job_category_fit": 1.0,
                "employment_type_fit": 1.0,
                "audience_fit": 1.0,
                "experience_level_fit": 1.0,
                "location_suitability": 1.0,
            }
            score = 100.0
            rationale = "Native central hiring workspace with direct publishing and end-to-end applicant tracking."
        else:
            emp_fit = 1.0 if employment_type in (p.suitable_job_types or []) else 0.35
            exp_fit = 1.0 if experience_level in (p.suitable_experience_levels or []) else 0.40
            cat_fit = 0.85 if is_tech and p.slug in ("linkedin", "wellfound", "indeed", "naukri", "internshala", "unstop", "foundit") else 0.65
            aud_fit = 0.75
            if employment_type == "internship" and p.slug in ("internshala", "unstop"):
                aud_fit = 0.98
            elif experience_level == "senior" and p.slug in ("linkedin", "naukri", "foundit"):
                aud_fit = 0.95
            elif is_startup_hint and p.slug == "wellfound":
                aud_fit = 0.92
            elif p.slug in ("linkedin", "indeed"):
                aud_fit = 0.88
            elif employment_type == "internship" and p.slug in ("naukri", "foundit"):
                aud_fit = 0.40
            loc_fit = 0.95 if work_mode == "remote" else (0.85 if location else 0.75)

            factors = {
                "job_category_fit": round(cat_fit, 2),
                "employment_type_fit": round(emp_fit, 2),
                "audience_fit": round(aud_fit, 2),
                "experience_level_fit": round(exp_fit, 2),
                "location_suitability": round(loc_fit, 2),
            }
            score = round(
                (cat_fit * 0.20 + emp_fit * 0.25 + aud_fit * 0.25 + exp_fit * 0.20 + loc_fit * 0.10) * 100,
                1,
            )
            rationale_bits = []
            if emp_fit >= 0.9:
                rationale_bits.append(f"strong fit for {employment_type.replace('_', ' ')} roles")
            if aud_fit >= 0.9:
                rationale_bits.append(f"aligned with {p.target_audience.lower()}")
            elif p.slug in ("linkedin", "indeed"):
                rationale_bits.append("broad professional reach across technical roles")
            if not rationale_bits:
                rationale_bits.append(f"general fit for {experience_level}-level openings")
            rationale = (
                f"Recommended because of {', '.join(rationale_bits)}. "
                "This score reflects role alignment only—not guaranteed applications or hires."
            )

        recommendations.append({
            "slug": p.slug,
            "name": p.name,
            "relevance_score": score,
            "rationale": rationale,
            "scoring_factors": factors,
            "target_audience": p.target_audience,
            "suitable_job_types": p.suitable_job_types,
            "publishing_method": p.publishing_method,
            "supports_oauth": p.supports_oauth,
            "supports_direct_api": p.supports_direct_api,
            "supports_updates": p.supports_updates,
            "supports_close": p.supports_close,
            "official_posting_url": p.official_posting_url,
            "api_eligibility_note": p.api_eligibility_note,
        })

    recommendations.sort(key=lambda r: r["relevance_score"], reverse=True)
    return recommendations


def format_job_for_platform(
    *,
    title: str,
    description: str,
    required_skills: list[str],
    preferred_skills: list[str],
    location: str | None,
    work_mode: str,
    apply_url: str,
    platform: RecruitmentPlatform,
) -> dict[str, Any]:
    """Create a platform-formatted draft without modifying the original VerityHire posting."""
    parts = [
        description.strip(),
        "",
        f"Required Skills: {', '.join(required_skills)}" if required_skills else "",
        f"Preferred Skills: {', '.join(preferred_skills)}" if preferred_skills else "",
        f"Work Mode & Location: {work_mode.title()}" + (f" — {location}" if location else ""),
        "",
        f"Apply via VerityHire: {apply_url}",
    ]
    body = "\n".join(line for line in parts if line is not None).strip()

    warnings: list[str] = []
    if not location and work_mode != "remote":
        warnings.append("Location is missing; add it before submitting externally.")
    if platform.char_limit_description and len(body) > platform.char_limit_description:
        warnings.append(
            f"Description exceeds {platform.name}'s {platform.char_limit_description}-char limit and was flagged (not silently cut)."
        )

    return {
        "platform_slug": platform.slug,
        "platform_name": platform.name,
        "formatted_title": title.strip()[:250],
        "formatted_description": body,
        "apply_url": apply_url,
        "official_posting_url": platform.official_posting_url,
        "publishing_method": platform.publishing_method,
        "warnings": warnings,
    }
