"""Grounded resume improvement engine (zero fabricated metrics or achievements)."""

import re
from typing import Any
import uuid

_WEAK_OPENERS = (
    "made ",
    "worked on ",
    "helped ",
    "did ",
    "was responsible for ",
    "responsible for ",
    "assisted in ",
    "created a ",
)
_METRIC_RE = re.compile(r"\b\d+(?:\.\d+)?%|\b\d+\+\b|\$\d+|\b\d+\s*(?:users|clients|requests|ms|x|hours|days)\b", re.I)


def generate_improvement_suggestions(
    parsed_resume: dict[str, Any],
    skill_evidence: list[dict[str, Any]],
    quality_analysis: dict[str, Any],
) -> list[dict[str, Any]]:
    """Build actionable, fact-grounded suggestions students can accept or reject."""
    suggestions: list[dict[str, Any]] = []
    sections = parsed_resume.get("sections", {})

    def add_suggestion(
        *,
        section: str,
        current_content: str,
        issue: str,
        why_weak: str,
        recommendation: str,
        improved_example: str,
    ) -> None:
        suggestions.append({
            "id": uuid.uuid4().hex[:12],
            "section": section,
            "current_content": current_content[:400],
            "issue": issue,
            "why_weak": why_weak,
            "recommendation": recommendation,
            "improved_example": improved_example[:450],
            "status": "pending",  # pending | accepted | rejected
        })

    # 1. Weak bullets in Projects / Experience
    for sec in ("projects", "experience"):
        text = sections.get(sec, "")
        for raw_line in text.splitlines():
            clean = re.sub(r"^(?:[-•*▪◦]|\d+[.)])\s+", "", raw_line.strip()).strip()
            if len(clean) < 12:
                continue
            low = clean.lower()
            matched_opener = next((op for op in _WEAK_OPENERS if low.startswith(op)), None)
            if matched_opener:
                remainder = clean[len(matched_opener):].strip()
                add_suggestion(
                    section=sec.title(),
                    current_content=clean,
                    issue="Passive or vague opening verb",
                    why_weak="Phrases like 'made' or 'worked on' hide your specific engineering contribution and scope.",
                    recommendation=(
                        "Start with an accurate action verb (e.g., 'Developed', 'Implemented', 'Designed') "
                        "and state the concrete module you built. Add genuine measurements only if you have them."
                    ),
                    improved_example=(
                        f"Developed {remainder} — [optional: specify your exact role, architecture, or verified metric]."
                    ),
                )
            elif len(clean.split()) <= 10 and not _METRIC_RE.search(clean) and sec == "experience":
                add_suggestion(
                    section="Experience",
                    current_content=clean,
                    issue="Short bullet lacks context",
                    why_weak="Brief statements make it harder for reviewers to understand technical depth or outcome.",
                    recommendation=(
                        "Expand this bullet using facts from your actual work: which tools you used and what problem it solved."
                    ),
                    improved_example=f"{clean.rstrip('.')} using [your actual tools/stack] to support [actual team/project goal].",
                )
            if len(suggestions) >= 5:
                break

    # 2. Bare skill mentions lacking supporting usage context
    mentioned_skills = [e["skill_name"] for e in skill_evidence if e.get("match_status") == "mentioned"]
    if mentioned_skills:
        listed = ", ".join(mentioned_skills[:5])
        add_suggestion(
            section="Technical Skills",
            current_content=f"Listed without usage context: {listed}",
            issue="Uncontextualized skill mentions",
            why_weak="Reviewers distinguish between listing a skill and describing where you genuinely applied it.",
            recommendation=(
                f"Where accurate, weave {listed} into the relevant Projects or Experience bullets "
                "explaining how you used them."
            ),
            improved_example=(
                f"Example pattern: 'Built [actual project feature] using {mentioned_skills[0]} to handle [actual task].'"
            ),
        )

    # 3. Missing summary
    if not parsed_resume.get("summary"):
        edu = (parsed_resume.get("education") or [{}])[0]
        deg = edu.get("degree") or "student/candidate"
        top_skills = [e["skill_name"] for e in skill_evidence if e.get("match_status") == "supported"][:3]
        skills_phrase = f" with hands-on work in {', '.join(top_skills)}" if top_skills else ""
        add_suggestion(
            section="Professional Summary",
            current_content="(No summary section detected)",
            issue="Missing concise summary",
            why_weak="A brief 2-line summary immediately frames your focus area and strongest verified skills.",
            recommendation="Add a truthful 2-sentence summary grounded in your actual background and target role.",
            improved_example=f"{deg}{skills_phrase}, focused on building maintainable software and learning through practical projects.",
        )

    # 4. Formatting & completeness issues
    for issue in quality_analysis.get("issues", [])[:3]:
        add_suggestion(
            section="Formatting",
            current_content=issue["description"],
            issue=issue["issue_type"].replace("_", " ").title(),
            why_weak="Structure and readability issues make resumes harder for both humans and parsers to scan.",
            recommendation=issue["suggested_improvement"],
            improved_example="Keep headings standard, dates consistent, and descriptions concise.",
        )

    # 5. Missing mandatory skills (honest note — NEVER tell student to falsely add them)
    missing_mand = [
        e["skill_name"]
        for e in skill_evidence
        if e.get("requirement_type") == "mandatory" and e.get("match_status") == "not_found"
    ]
    if missing_mand:
        listed_m = ", ".join(missing_mand[:5])
        add_suggestion(
            section="Achievements & Skill Gaps",
            current_content=f"Missing mandatory JD skills: {listed_m}",
            issue="Unmatched mandatory requirements",
            why_weak="These requirements appear in the job description but were not found in your resume.",
            recommendation=(
                "Only add these skills if you genuinely possess them. Otherwise, consider building a small, "
                "documented project using them before applying."
            ),
            improved_example=f"If you already have experience with {missing_mand[0]}, describe the real project where you applied it.",
        )

    return suggestions[:10]
