"""Structured resume text extraction (zero fabrication; preserves raw text)."""

import re
from typing import Any

from app.ai_engine.skill_taxonomy import extract_skills_from_text
from app.resume_parser.pdf_parser import ExtractedDocument

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s\-.]?)?(?:\(?\d{3,5}\)?[\s\-.]?)\d{3,5}[\s\-.]?\d{3,5}\b")
_LINKEDIN_RE = re.compile(r"https?://(?:www\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+/?", re.I)
_GITHUB_RE = re.compile(r"https?://(?:www\.)?github\.com/[A-Za-z0-9\-_]+/?", re.I)
_URL_RE = re.compile(r"https?://[^\s<>\"')]+", re.I)
_YEAR_RE = re.compile(r"\b(19[89]\d|20[0-3]\d)\b")
_GPA_RE = re.compile(r"(?:cgpa|gpa|percentage|grade)[:\s]*([0-9]+(?:\.[0-9]+)?(?:\s*/\s*(?:10|4(?:\.0)?|100)|\s*%)?)", re.I)
_DURATION_RE = re.compile(
    r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{4}|\d{1,2}/\d{4}|\b\d{4}\b)"
    r"\s*(?:-|–|—|to)\s*"
    r"(?:present|current|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{4}|\d{1,2}/\d{4}|\b\d{4}\b)",
    re.I,
)
_YEARS_SPAN_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\b", re.I)

_SECTION_HEADERS: dict[str, tuple[str, ...]] = {
    "summary": ("summary", "professional summary", "objective", "career objective", "about me", "profile"),
    "education": ("education", "academic background", "academics", "qualifications"),
    "experience": (
        "experience",
        "work experience",
        "professional experience",
        "employment",
        "internships",
        "internship experience",
        "work history",
    ),
    "projects": ("projects", "key projects", "academic projects", "personal projects", "selected projects"),
    "skills": (
        "skills",
        "technical skills",
        "core competencies",
        "technologies",
        "tech stack",
        "tools & technologies",
        "skills & tools",
    ),
    "certifications": ("certifications", "certificates", "licenses & certifications", "courses & certifications"),
    "achievements": ("achievements", "awards", "honors", "honours", "accomplishments", "publications", "hackathons"),
}

_DEGREE_RE = re.compile(
    r"\b(B\.?Tech|M\.?Tech|B\.?E\.?|M\.?E\.?|B\.?Sc\.?|M\.?Sc\.?|B\.?S\.?|M\.?S\.?|BCA|MCA|BBA|MBA|Ph\.?D|Bachelor(?:'s)?|Master(?:'s)?|Diploma)\b",
    re.I,
)


def _match_section_header(line: str) -> str | None:
    cleaned = re.sub(r"[:\-–—|_]+$", "", line.strip()).strip().lower()
    if not cleaned or len(cleaned) > 40 or len(cleaned.split()) > 4:
        return None
    for section_key, variants in _SECTION_HEADERS.items():
        if cleaned in variants:
            return section_key
    return None


def split_sections(text: str) -> dict[str, str]:
    """Segment extracted resume text into canonical labeled sections."""
    sections: dict[str, list[str]] = {k: [] for k in (*_SECTION_HEADERS.keys(), "header", "other")}
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        matched = _match_section_header(line)
        if matched:
            current = matched
            continue
        sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def _extract_personal_info(text: str, header_text: str, links: list[str]) -> dict[str, Any]:
    all_urls = list(dict.fromkeys([*links, *_URL_RE.findall(text)]))
    email_match = _EMAIL_RE.search(text)
    phone_match = _PHONE_RE.search(text)
    linkedin_match = _LINKEDIN_RE.search(" ".join(all_urls) + " " + text)
    github_match = _GITHUB_RE.search(" ".join(all_urls) + " " + text)

    portfolio_url = None
    for url in all_urls:
        low = url.lower()
        if "linkedin.com" not in low and "github.com" not in low and not low.startswith("mailto:"):
            portfolio_url = url
            break

    # Guess candidate full name strictly from first non-contact line of header
    full_name = None
    for line in header_text.splitlines():
        candidate = line.strip()
        if (
            2 <= len(candidate.split()) <= 4
            and "@" not in candidate
            and not re.search(r"\d{4,}", candidate)
            and "http" not in candidate.lower()
            and not any(tok in candidate.lower() for tok in ("resume", "curriculum vitae", "cv", "profile"))
        ):
            full_name = candidate
            break

    return {
        "full_name": full_name,
        "email": email_match.group(0).lower() if email_match else None,
        "phone": phone_match.group(0).strip() if phone_match else None,
        "linkedin_url": linkedin_match.group(0) if linkedin_match else None,
        "github_url": github_match.group(0) if github_match else None,
        "portfolio_url": portfolio_url,
    }


def _extract_education(section_text: str) -> list[dict[str, Any]]:
    if not section_text:
        return []
    entries: list[dict[str, Any]] = []
    lines = [ln.strip() for ln in section_text.splitlines() if ln.strip()]
    chunk: list[str] = []

    def flush() -> None:
        if not chunk:
            return
        joined = " | ".join(chunk)
        deg = _DEGREE_RE.search(joined)
        years = _YEAR_RE.findall(joined)
        gpa = _GPA_RE.search(joined)
        institution = chunk[0]
        if deg and deg.group(0).lower() in chunk[0].lower() and len(chunk) > 1:
            institution = chunk[1]
        entries.append({
            "institution": institution[:200],
            "degree": deg.group(0) if deg else None,
            "department": None,
            "graduation_year": int(years[-1]) if years else None,
            "score": gpa.group(1).strip() if gpa else None,
            "raw_excerpt": joined[:400],
        })

    for line in lines:
        is_new_entry = bool(_DEGREE_RE.search(line)) and bool(chunk) and any(_DEGREE_RE.search(c) for c in chunk)
        if is_new_entry:
            flush()
            chunk = [line]
        else:
            chunk.append(line)
    flush()
    return entries[:6]


def _extract_experience(section_text: str) -> list[dict[str, Any]]:
    if not section_text:
        return []
    lines = [ln.strip() for ln in section_text.splitlines() if ln.strip()]
    entries: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for line in lines:
        is_bullet = bool(re.match(r"^(?:[-•*▪◦▸►]|\d+[.)])\s+", line))
        clean_line = re.sub(r"^(?:[-•*▪◦▸►]|\d+[.)])\s+", "", line).strip()
        dur_match = _DURATION_RE.search(line)
        if not is_bullet and (dur_match or current is None or len(line.split()) <= 10 and " | " in line):
            if current is not None:
                entries.append(current)
            current = {
                "title_or_company": clean_line[:200],
                "duration": dur_match.group(0) if dur_match else None,
                "responsibilities": [],
            }
        else:
            if current is None:
                current = {"title_or_company": "Experience Entry", "duration": None, "responsibilities": []}
            if dur_match and not current["duration"]:
                current["duration"] = dur_match.group(0)
            current["responsibilities"].append(clean_line)

    if current is not None:
        entries.append(current)
    return entries[:10]


def _extract_projects(section_text: str) -> list[dict[str, Any]]:
    if not section_text:
        return []
    lines = [ln.strip() for ln in section_text.splitlines() if ln.strip()]
    projects: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for line in lines:
        is_bullet = bool(re.match(r"^(?:[-•*▪◦▸►]|\d+[.)])\s+", line))
        clean_line = re.sub(r"^(?:[-•*▪◦▸►]|\d+[.)])\s+", "", line).strip()
        if not is_bullet and len(clean_line.split()) <= 12 and not clean_line.endswith("."):
            if current is not None:
                techs = extract_skills_from_text(" ".join([current["name"], current["description"]]))
                current["technologies"] = [s for grp in techs.values() for s in grp]
                projects.append(current)
            urls = _URL_RE.findall(clean_line)
            gh_url = next((u for u in urls if "github.com" in u.lower()), None)
            dep_url = next((u for u in urls if "github.com" not in u.lower()), None)
            current = {
                "name": re.sub(r"https?://\S+", "", clean_line).strip(" |-–—:")[:160] or "Project",
                "description": "",
                "technologies": [],
                "github_url": gh_url,
                "deployment_url": dep_url,
            }
        else:
            if current is None:
                current = {
                    "name": "Project",
                    "description": "",
                    "technologies": [],
                    "github_url": None,
                    "deployment_url": None,
                }
            urls = _URL_RE.findall(clean_line)
            for u in urls:
                if "github.com" in u.lower() and not current["github_url"]:
                    current["github_url"] = u
                elif "github.com" not in u.lower() and not current["deployment_url"]:
                    current["deployment_url"] = u
            current["description"] = f"{current['description']} {clean_line}".strip()

    if current is not None:
        techs = extract_skills_from_text(" ".join([current["name"], current["description"]]))
        current["technologies"] = [s for grp in techs.values() for s in grp]
        projects.append(current)
    return projects[:10]


def _extract_list_lines(section_text: str, limit: int = 12) -> list[str]:
    if not section_text:
        return []
    out: list[str] = []
    for raw in section_text.splitlines():
        cleaned = re.sub(r"^(?:[-•*▪◦▸►]|\d+[.)])\s+", "", raw.strip()).strip()
        if cleaned:
            out.append(cleaned[:300])
    return out[:limit]


def _estimate_experience_years(text: str, experience_entries: list[dict[str, Any]]) -> float | None:
    """Conservatively estimate total years of experience only when explicitly evidenced."""
    explicit = [float(m.group(1)) for m in _YEARS_SPAN_RE.finditer(text)]
    if explicit:
        return max(explicit)
    # Count unique duration ranges mentioning concrete years
    total_months = 0
    for entry in experience_entries:
        dur = entry.get("duration") or ""
        years = [int(y) for y in _YEAR_RE.findall(dur)]
        if len(years) >= 2 and years[1] >= years[0]:
            total_months += max(1, (years[1] - years[0]) * 12)
        elif "present" in dur.lower() or "current" in dur.lower():
            if years:
                total_months += max(6, (2026 - years[0]) * 12)
    return round(total_months / 12.0, 1) if total_months > 0 else None


def extract_structured_resume(doc: ExtractedDocument) -> dict[str, Any]:
    """Convert ExtractedDocument into structured, non-fabricated resume JSON."""
    sections = split_sections(doc.text)
    personal_info = _extract_personal_info(doc.text, sections.get("header", ""), doc.links)
    education = _extract_education(sections.get("education", ""))
    experience = _extract_experience(sections.get("experience", ""))
    projects = _extract_projects(sections.get("projects", ""))
    skills = extract_skills_from_text(doc.text)
    certifications = _extract_list_lines(sections.get("certifications", ""))
    achievements = _extract_list_lines(sections.get("achievements", ""))

    estimated_years = _estimate_experience_years(
        "\n".join([sections.get("summary", ""), sections.get("experience", "")]),
        experience,
    )

    confidence_signals = [
        bool(personal_info.get("email")),
        bool(sections.get("skills")),
        bool(sections.get("education")),
        bool(sections.get("experience") or sections.get("projects")),
        doc.word_count >= 120,
    ]
    extraction_confidence = round(sum(confidence_signals) / len(confidence_signals), 2)

    return {
        "personal_info": personal_info,
        "summary": sections.get("summary", "") or None,
        "education": education,
        "experience": experience,
        "projects": projects,
        "skills": skills,
        "certifications": certifications,
        "achievements": achievements,
        "estimated_experience_years": estimated_years,
        "sections": sections,
        "links": doc.links,
        "extraction_confidence": extraction_confidence,
        "is_scanned_suspect": doc.is_scanned_suspect,
        "page_count": doc.page_count,
        "word_count": doc.word_count,
    }
