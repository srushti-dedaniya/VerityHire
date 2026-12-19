"""Explainable hybrid matching, evidence mapping, and weighted score normalization."""

from typing import Any

from app.ai_engine.skill_taxonomy import find_skill_mentions_in_text
from app.core.config import get_settings
from app.matching_engine.embeddings import get_similarity_provider

MODEL_PIPELINE_VERSION = "verityhire-hybrid-v1"

# Priority weights when scoring skills
_PRIORITY_WEIGHTS = {
    "mandatory": 1.0,
    "preferred": 0.5,
    "optional": 0.3,
}


def _locate_skill_evidence(skill: str, sections: dict[str, str]) -> dict[str, Any]:
    """Classify skill evidence strictly from observed resume text (zero fabrication)."""
    demonstrated_sections = ("experience", "projects", "achievements", "summary")
    for sec in demonstrated_sections:
        lines = find_skill_mentions_in_text(skill, sections.get(sec, ""))
        if lines:
            excerpt = lines[0][:280]
            return {
                "match_status": "supported",
                "resume_section": sec,
                "evidence_text": excerpt,
                "confidence": 0.90 if sec in ("experience", "projects") else 0.72,
                "explanation": (
                    f"Supported by resume description in the {sec.title()} section. "
                    "External repository/certificate verification is pending (Phase C)."
                ),
            }

    # Check if only listed in skills / header / education / certifications
    mention_sections = ("skills", "certifications", "education", "other", "header")
    for sec in mention_sections:
        lines = find_skill_mentions_in_text(skill, sections.get(sec, ""))
        if lines:
            excerpt = lines[0][:240]
            status = "external_verification_pending" if sec == "certifications" else "mentioned"
            return {
                "match_status": status,
                "resume_section": sec,
                "evidence_text": excerpt,
                "confidence": 0.60 if status == "external_verification_pending" else 0.55,
                "explanation": (
                    f"Mentioned in the {sec.title()} section without detailed usage evidence. "
                    "Describe where you applied this skill in a project or role to strengthen coverage."
                ),
            }

    return {
        "match_status": "not_found",
        "resume_section": None,
        "evidence_text": None,
        "confidence": 0.0,
        "explanation": "Not found in the extracted resume text.",
    }


def _score_experience(
    parsed_resume: dict[str, Any],
    parsed_jd: dict[str, Any],
) -> tuple[float | None, str]:
    required = parsed_jd.get("required_experience_years")
    candidate_years = parsed_resume.get("estimated_experience_years")
    exp_entries = parsed_resume.get("experience", [])

    if required is None:
        if exp_entries:
            return None, "JD does not specify mandatory years of experience; dimension normalized out."
        return None, "JD does not specify years of experience; dimension normalized out."

    if required <= 0:
        return 100.0, "Entry-level/0+ years requirement satisfied."

    if candidate_years is None:
        if exp_entries:
            return 55.0, (
                f"JD requests {required:g}+ year(s). Relevant experience entries were found, "
                "but exact duration could not be reliably extracted."
            )
        return 15.0, f"JD requests {required:g}+ year(s), but no clear experience duration was found."

    ratio = min(1.0, candidate_years / required)
    score = round(ratio * 100.0, 1)
    return score, f"Estimated {candidate_years:g} year(s) from resume dates vs {required:g}+ year(s) requested."


def _score_projects(
    parsed_resume: dict[str, Any],
    jd_skills: list[str],
    similarity_fn,
    jd_corpus: str,
) -> tuple[float | None, str]:
    projects = parsed_resume.get("projects", [])
    if not projects:
        return 25.0, "No structured Projects section found; add relevant projects to demonstrate applied skills."

    proj_text = " ".join(f"{p.get('name', '')} {p.get('description', '')}" for p in projects)
    matched_in_projects = [
        s for s in jd_skills if find_skill_mentions_in_text(s, proj_text)
    ]
    tech_overlap = (len(matched_in_projects) / len(jd_skills)) if jd_skills else 0.5
    sem = similarity_fn(proj_text, jd_corpus)
    score = round(min(100.0, (0.65 * tech_overlap + 0.35 * sem) * 100.0), 1)
    return score, (
        f"Found {len(projects)} project(s); {len(matched_in_projects)} of {len(jd_skills)} "
        "JD skill(s) referenced inside project descriptions."
    )


def _score_education(
    parsed_resume: dict[str, Any],
    parsed_jd: dict[str, Any],
) -> tuple[float | None, str]:
    edu_reqs = parsed_jd.get("education_requirements", [])
    if not edu_reqs:
        return None, "JD does not specify explicit education requirements; dimension normalized out."
    edu_entries = parsed_resume.get("education", [])
    if not edu_entries:
        return 30.0, f"JD mentions education ({', '.join(edu_reqs[:2])}), but no Education section was detected."

    edu_text = " ".join(str(e.get("raw_excerpt", "")) for e in edu_entries).lower()
    matched = [r for r in edu_reqs if r.lower() in edu_text]
    if matched:
        return 100.0, f"Education aligns with JD mention(s): {', '.join(matched[:2])}."
    return 70.0, "Education section is present; verify exact degree equivalence with JD requirements."


def evaluate_match(
    parsed_resume: dict[str, Any],
    parsed_jd: dict[str, Any],
    quality_analysis: dict[str, Any],
) -> dict[str, Any]:
    """Compute explainable Compatibility, Quality, and Evidence Coverage scores."""
    settings = get_settings()
    provider = get_similarity_provider()
    sections = parsed_resume.get("sections", {})

    # Assemble unique prioritized JD skills
    skill_specs: list[tuple[str, str]] = []
    seen: set[str] = set()
    for req_type, key in (
        ("mandatory", "required_skills"),
        ("preferred", "preferred_skills"),
        ("optional", "optional_skills"),
    ):
        for skill in parsed_jd.get(key, []):
            if skill not in seen:
                seen.add(skill)
                skill_specs.append((skill, req_type))

    evidence_rows: list[dict[str, Any]] = []
    weighted_earned = 0.0
    weighted_total = 0.0
    supported_count = 0
    matched_count = 0
    mandatory_total = 0
    mandatory_matched = 0

    for skill, req_type in skill_specs:
        pw = _PRIORITY_WEIGHTS[req_type]
        weighted_total += pw
        if req_type == "mandatory":
            mandatory_total += 1

        ev = _locate_skill_evidence(skill, sections)
        status = ev["match_status"]
        if status == "supported":
            earned = pw * 1.0
            supported_count += 1
            matched_count += 1
            if req_type == "mandatory":
                mandatory_matched += 1
        elif status in ("mentioned", "external_verification_pending"):
            earned = pw * 0.70
            matched_count += 1
            if req_type == "mandatory":
                mandatory_matched += 1
        else:
            earned = 0.0

        weighted_earned += earned
        evidence_rows.append({
            "skill_name": skill,
            "requirement_type": req_type,
            "evidence_text": ev["evidence_text"],
            "resume_section": ev["resume_section"],
            "match_status": status,
            "confidence": ev["confidence"],
            "score_contribution": round((earned / max(weighted_total, 1e-9)) * 100.0, 2) if earned > 0 else 0.0,
            "explanation": ev["explanation"],
        })

    # Recompute exact normalized contribution per row once total weight is known
    if weighted_total > 0:
        for row in evidence_rows:
            pw = _PRIORITY_WEIGHTS[row["requirement_type"]]
            mult = 1.0 if row["match_status"] == "supported" else (
                0.70 if row["match_status"] in ("mentioned", "external_verification_pending") else 0.0
            )
            row["score_contribution"] = round((pw * mult / weighted_total) * 100.0, 2)

    skills_score = round((weighted_earned / weighted_total) * 100.0, 1) if weighted_total > 0 else None
    jd_skill_names = [s for s, _ in skill_specs]
    jd_corpus = parsed_jd.get("requirements_corpus", "")
    resume_corpus = " ".join(
        sections.get(k, "") for k in ("summary", "experience", "projects", "skills", "education", "achievements")
    )

    exp_score, exp_note = _score_experience(parsed_resume, parsed_jd)
    proj_score, proj_note = _score_projects(parsed_resume, jd_skill_names, provider.similarity, jd_corpus)
    edu_score, edu_note = _score_education(parsed_resume, parsed_jd)
    semantic_raw = provider.similarity(resume_corpus, jd_corpus)
    semantic_score = round(semantic_raw * 100.0, 1)
    completeness_score = float(quality_analysis.get("completeness_score", 0.0))

    # Dynamic weight normalization across applicable (non-None) categories
    raw_dimensions: list[tuple[str, float | None, float, str]] = [
        ("skills", skills_score, settings.score_weight_skills, f"{matched_count} of {len(skill_specs)} JD skill(s) found ({supported_count} with usage context)."),
        ("experience", exp_score, settings.score_weight_experience, exp_note),
        ("projects", proj_score, settings.score_weight_projects, proj_note),
        ("education", edu_score, settings.score_weight_education, edu_note),
        ("semantic", semantic_score, settings.score_weight_semantic, f"Content similarity via {provider.model_id}."),
        ("completeness", completeness_score, settings.score_weight_completeness, "Contact details and core section completeness."),
    ]
    active_weight_sum = sum(w for _, s, w, _ in raw_dimensions if s is not None)
    weighted_score = 0.0
    breakdown: dict[str, Any] = {
        "dimensions": {},
        "normalization_applied": active_weight_sum < 0.999,
        "embedding_model": provider.model_id,
        "mandatory_coverage": {
            "matched": mandatory_matched,
            "total": mandatory_total,
            "percent": round((mandatory_matched / mandatory_total) * 100.0, 1) if mandatory_total else 100.0,
        },
        "disclaimer": (
            "Job Compatibility Score measures alignment between extracted resume text and JD requirements. "
            "It is NOT a hiring probability or verified truth score."
        ),
    }

    for name, score, base_weight, note in raw_dimensions:
        if score is not None and active_weight_sum > 0:
            eff_weight = round(base_weight / active_weight_sum, 4)
            weighted_score += score * eff_weight
        else:
            eff_weight = 0.0
        breakdown["dimensions"][name] = {
            "score": score,
            "base_weight": base_weight,
            "effective_weight": eff_weight,
            "applicable": score is not None,
            "explanation": note,
        }

    job_compatibility_score = round(max(0.0, min(100.0, weighted_score)), 1)
    resume_quality_score = round(float(quality_analysis.get("overall_quality_score", 0.0)), 1)

    # Evidence coverage strictly reflects how many matched JD skills have supporting descriptions
    if skill_specs:
        evidence_coverage_score = round((supported_count / len(skill_specs)) * 100.0, 1)
    else:
        evidence_coverage_score = 0.0

    # Honest strengths & weaknesses
    strengths: list[str] = []
    weaknesses: list[str] = []

    if mandatory_total and mandatory_matched == mandatory_total:
        strengths.append(f"Covers all {mandatory_total} detected mandatory JD skill(s).")
    elif mandatory_total:
        missing_mand = [
            r["skill_name"]
            for r in evidence_rows
            if r["requirement_type"] == "mandatory" and r["match_status"] == "not_found"
        ]
        if missing_mand:
            weaknesses.append(f"Missing mandatory JD skill(s): {', '.join(missing_mand[:6])}.")

    if supported_count > 0:
        strengths.append(f"{supported_count} skill(s) include practical usage context in experience or projects.")
    mentioned_only = [r["skill_name"] for r in evidence_rows if r["match_status"] == "mentioned"]
    if mentioned_only:
        weaknesses.append(
            f"{len(mentioned_only)} skill(s) appear only as bare mentions without project/role context: "
            f"{', '.join(mentioned_only[:5])}."
        )
    if (proj_score or 0) >= 70:
        strengths.append("Project descriptions demonstrate clear alignment with the target role.")
    elif (proj_score or 0) < 40:
        weaknesses.append("Project descriptions show limited alignment or are missing.")

    if resume_quality_score >= 80:
        strengths.append("Resume formatting, readability, and section hierarchy are clean.")
    elif resume_quality_score < 65:
        weaknesses.append("Resume formatting and completeness need refinement for clarity.")

    return {
        "match_score": job_compatibility_score,
        "resume_quality_score": resume_quality_score,
        "evidence_coverage_score": evidence_coverage_score,
        "score_breakdown": breakdown,
        "skill_evidence": evidence_rows,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "model_version": f"{MODEL_PIPELINE_VERSION}+{provider.model_id}",
    }
