"""Job Description (JD) parsing engine distinguishing mandatory vs preferred requirements."""

import re
from typing import Any

from app.ai_engine.skill_taxonomy import extract_skills_from_text, flatten_skills

_MANDATORY_HINTS = (
    "required",
    "requirements",
    "must have",
    "must-have",
    "qualifications",
    "minimum qualifications",
    "mandatory",
    "essential",
    "what you bring",
    "you have",
    "strong experience",
)
_PREFERRED_HINTS = (
    "preferred",
    "nice to have",
    "nice-to-have",
    "bonus",
    "plus",
    "desirable",
    "good to have",
    "optional",
    "preferred qualifications",
)
_RESPONSIBILITY_HINTS = (
    "responsibilities",
    "what you will do",
    "role overview",
    "day to day",
    "key duties",
)
_BOILERPLATE_HINTS = (
    "about us",
    "about the company",
    "equal opportunity",
    "benefits",
    "perks",
    "who we are",
    "our mission",
)
_EXP_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:\+|to\s*\d+|-\s*\d+)?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)", re.I)
_EDU_RE = re.compile(
    r"\b(bachelor(?:'s)?|master(?:'s)?|ph\.?d|b\.?tech|m\.?tech|b\.?e\.?|b\.?s\.?|m\.?s\.?|computer science|engineering degree|relevant degree)\b",
    re.I,
)
_CERT_RE = re.compile(r"\b(aws certified|gcp|azure certified|cissp|pmp|cka|ckad|certification|certified)\b", re.I)


def parse_job_description(raw_text: str, explicit_title: str | None = None) -> dict[str, Any]:
    """Parse JD text into structured mandatory, preferred, and optional requirements."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    buckets: dict[str, list[str]] = {
        "mandatory": [],
        "preferred": [],
        "responsibilities": [],
        "boilerplate": [],
        "general": [],
    }
    current_bucket = "general"

    for line in lines:
        low = line.lower().strip(":- ")
        is_short_header = len(line.split()) <= 6
        if is_short_header:
            if any(h in low for h in _PREFERRED_HINTS):
                current_bucket = "preferred"
                continue
            if any(h in low for h in _MANDATORY_HINTS):
                current_bucket = "mandatory"
                continue
            if any(h in low for h in _RESPONSIBILITY_HINTS):
                current_bucket = "responsibilities"
                continue
            if any(h in low for h in _BOILERPLATE_HINTS):
                current_bucket = "boilerplate"
                continue

        # Line-level classification override
        line_low = line.lower()
        if any(h in line_low for h in ("preferred", "nice to have", "bonus", "plus", "good to have")):
            buckets["preferred"].append(line)
        elif any(h in line_low for h in ("must have", "required", "mandatory", "minimum")):
            buckets["mandatory"].append(line)
        else:
            buckets[current_bucket].append(line)

    mandatory_text = "\n".join(buckets["mandatory"])
    preferred_text = "\n".join(buckets["preferred"])
    responsibilities_text = "\n".join(buckets["responsibilities"])
    general_text = "\n".join(buckets["general"])

    mandatory_skills = flatten_skills(extract_skills_from_text(mandatory_text))
    preferred_skills = [
        s for s in flatten_skills(extract_skills_from_text(preferred_text)) if s not in mandatory_skills
    ]
    general_skills = [
        s
        for s in flatten_skills(extract_skills_from_text("\n".join([responsibilities_text, general_text])))
        if s not in mandatory_skills and s not in preferred_skills
    ]

    # If the JD had no explicit "Requirements" header, treat non-boilerplate skills as mandatory
    if not mandatory_skills and general_skills:
        mandatory_skills = general_skills
        optional_skills: list[str] = []
    else:
        optional_skills = general_skills

    # Separate technical vs soft skills
    all_grouped = extract_skills_from_text("\n".join([mandatory_text, preferred_text, responsibilities_text, general_text]))
    soft_set = set(all_grouped.get("soft_skills", []))
    technical_requirements = [
        s for s in [*mandatory_skills, *preferred_skills, *optional_skills] if s not in soft_set
    ]

    # Experience extraction
    exp_matches_mand = [float(m.group(1)) for m in _EXP_RE.finditer("\n".join([mandatory_text, general_text]))]
    exp_matches_pref = [float(m.group(1)) for m in _EXP_RE.finditer(preferred_text)]
    required_exp = max(exp_matches_mand) if exp_matches_mand else None
    preferred_exp = max(exp_matches_pref) if exp_matches_pref else None

    # Education extraction (exclude boilerplate company paragraphs)
    req_corpus = "\n".join([mandatory_text, preferred_text, general_text])
    edu_reqs = list(dict.fromkeys(m.group(0).strip() for m in _EDU_RE.finditer(req_corpus)))
    cert_reqs = [
        line for line in [*buckets["mandatory"], *buckets["preferred"], *buckets["general"]] if _CERT_RE.search(line)
    ][:6]

    # Job title guess only when explicit title not supplied
    inferred_title = explicit_title.strip() if explicit_title and explicit_title.strip() else None
    if not inferred_title and lines:
        first_line = re.sub(r"^(?:job title|role|position)[:\s]*", "", lines[0], flags=re.I).strip()
        if 2 <= len(first_line) <= 100:
            inferred_title = first_line

    # Clean bulletized responsibilities
    responsibilities = [
        re.sub(r"^(?:[-•*▪◦]|\d+[.)])\s+", "", ln).strip()
        for ln in buckets["responsibilities"][:12]
    ]

    return {
        "job_title": inferred_title or "Target Position",
        "required_skills": mandatory_skills,
        "preferred_skills": preferred_skills,
        "optional_skills": optional_skills,
        "technical_requirements": technical_requirements,
        "soft_skills": list(soft_set),
        "required_experience_years": required_exp,
        "preferred_experience_years": preferred_exp,
        "education_requirements": edu_reqs,
        "certifications": cert_reqs,
        "responsibilities": responsibilities,
        "requirements_corpus": req_corpus.strip() or raw_text.strip(),
        "classification_counts": {
            "mandatory": len(mandatory_skills),
            "preferred": len(preferred_skills),
            "optional": len(optional_skills),
        },
    }
