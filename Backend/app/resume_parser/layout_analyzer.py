"""Resume formatting, readability, structure, and completeness analyzer."""

from collections import Counter
import re
from typing import Any

from app.resume_parser.pdf_parser import ExtractedDocument

_DATE_PATTERNS = {
    "month_year": re.compile(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{4}\b", re.I),
    "numeric_slash": re.compile(r"\b\d{1,2}/\d{4}\b"),
    "iso_year_month": re.compile(r"\b\d{4}-\d{2}\b"),
}
_BULLET_RE = re.compile(r"^\s*(?:[-•*▪◦▸►]|\d+[.)])\s+")


def analyze_resume_layout(
    doc: ExtractedDocument,
    sections: dict[str, str],
    personal_info: dict[str, Any],
) -> dict[str, Any]:
    """Compute separate formatting, readability, structure, and completeness scores + issues."""
    issues: list[dict[str, str]] = []
    text = doc.text
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    # 1. Section completeness & hierarchy
    core_sections = ["education", "skills", "projects", "experience"]
    present_core = [s for s in core_sections if sections.get(s, "").strip()]
    missing_core = [s for s in core_sections if not sections.get(s, "").strip()]

    structure_score = 100.0
    if "education" in missing_core:
        structure_score -= 18
        issues.append({
            "issue_type": "missing_section",
            "severity": "high",
            "description": "No clearly labeled Education section heading was detected.",
            "suggested_improvement": "Add a standard 'Education' heading with institution, degree, and graduation year.",
        })
    if "skills" in missing_core:
        structure_score -= 20
        issues.append({
            "issue_type": "missing_section",
            "severity": "high",
            "description": "No clearly labeled Skills section heading was detected.",
            "suggested_improvement": "Group technical and soft skills under a 'Skills' or 'Technical Skills' heading.",
        })
    if "experience" in missing_core and "projects" in missing_core:
        structure_score -= 25
        issues.append({
            "issue_type": "missing_section",
            "severity": "high",
            "description": "Neither an Experience nor a Projects section was detected.",
            "suggested_improvement": "Add an Experience or Projects section detailing what you built and the tools used.",
        })
    elif "projects" in missing_core:
        structure_score -= 8
        issues.append({
            "issue_type": "missing_section",
            "severity": "low",
            "description": "No dedicated Projects section was detected.",
            "suggested_improvement": "If you have relevant coursework or portfolio projects, add a 'Projects' section.",
        })

    # 2. Contact completeness
    completeness_score = 100.0
    missing_contacts: list[str] = []
    if not personal_info.get("email"):
        completeness_score -= 20
        missing_contacts.append("email address")
    if not personal_info.get("phone"):
        completeness_score -= 12
        missing_contacts.append("phone number")
    if not personal_info.get("linkedin_url") and not personal_info.get("github_url"):
        completeness_score -= 10
        missing_contacts.append("LinkedIn or GitHub profile URL")
    if not personal_info.get("full_name"):
        completeness_score -= 15
        missing_contacts.append("clear candidate name at top of document")

    if missing_contacts:
        issues.append({
            "issue_type": "missing_contact_info",
            "severity": "medium",
            "description": f"Missing or undetected contact details: {', '.join(missing_contacts)}.",
            "suggested_improvement": "Place your name, email, phone, and relevant links (LinkedIn/GitHub) cleanly at the top.",
        })

    # 3. Formatting & date consistency
    formatting_score = 100.0
    date_styles_found = [
        name for name, pattern in _DATE_PATTERNS.items() if len(pattern.findall(text)) >= 1
    ]
    if len(date_styles_found) > 1:
        formatting_score -= 10
        issues.append({
            "issue_type": "inconsistent_dates",
            "severity": "low",
            "description": f"Mixed date formats detected ({', '.join(date_styles_found)}).",
            "suggested_improvement": "Use one consistent date style throughout (for example, 'May 2024 – Aug 2025').",
        })

    # Excessive length check
    if doc.page_count > 2 or doc.word_count > 1200:
        formatting_score -= 12
        issues.append({
            "issue_type": "excessive_length",
            "severity": "medium",
            "description": f"Document spans {doc.page_count} page(s) and {doc.word_count} words.",
            "suggested_improvement": "Trim older or less relevant bullets to keep the resume concise and easy to scan.",
        })
    elif doc.word_count < 120:
        completeness_score -= 25
        issues.append({
            "issue_type": "too_brief",
            "severity": "high",
            "description": f"Resume contains only {doc.word_count} words, which may omit key context.",
            "suggested_improvement": "Expand project and experience descriptions with responsibilities, technologies, and outcomes.",
        })

    # Suspicious / broken link formatting
    for link in doc.links:
        if any(token in link.lower() for token in ("localhost", "127.0.0.1", "file://", "javascript:")):
            formatting_score -= 8
            issues.append({
                "issue_type": "suspicious_link",
                "severity": "medium",
                "description": f"Non-public or invalid link detected: {link[:80]}.",
                "suggested_improvement": "Replace local or malformed URLs with publicly accessible links.",
            })

    # Repeated content lines
    normalized_lines = [ln.lower() for ln in lines if len(ln) >= 35]
    line_counts = Counter(normalized_lines)
    repeated = [ln for ln, count in line_counts.items() if count >= 2]
    if repeated:
        formatting_score -= 10
        issues.append({
            "issue_type": "repeated_content",
            "severity": "low",
            "description": f"Detected {len(repeated)} repeated sentence(s) or bullet line(s).",
            "suggested_improvement": "Remove duplicate wording to keep each line focused on unique contributions.",
        })

    # 4. Readability: dense paragraphs & bullet clarity
    readability_score = 100.0
    dense_paragraphs = [ln for ln in lines if len(ln.split()) > 65]
    if dense_paragraphs:
        readability_score -= min(25, len(dense_paragraphs) * 10)
        issues.append({
            "issue_type": "dense_paragraph",
            "severity": "medium",
            "description": f"Found {len(dense_paragraphs)} long text block(s) exceeding 65 words.",
            "suggested_improvement": "Break dense paragraphs into concise bullet points starting with strong action verbs.",
        })

    bullet_lines = [ln for ln in text.splitlines() if _BULLET_RE.match(ln)]
    if len(lines) >= 12 and len(bullet_lines) < 3:
        readability_score -= 12
        issues.append({
            "issue_type": "few_bullets",
            "severity": "low",
            "description": "Very few structured bullet points were detected.",
            "suggested_improvement": "Use short bullet points for responsibilities and project contributions.",
        })

    # Multi-column note (observational, NEVER auto-penalized as ATS-incompatible)
    if doc.estimated_columns > 1:
        issues.append({
            "issue_type": "layout_observation",
            "severity": "low",
            "description": (
                "Multi-column layout observed. Two-column resumes can still parse well, "
                "but verify extracted text order in the preview."
            ),
            "suggested_improvement": "Ensure section titles and dates remain clearly associated after text extraction.",
        })

    if doc.is_scanned_suspect:
        formatting_score = min(formatting_score, 30.0)
        issues.append({
            "issue_type": "ocr_required",
            "severity": "high",
            "description": "Minimal selectable text extracted; document appears scanned or image-based.",
            "suggested_improvement": "Export your resume as a text-selectable PDF or DOCX rather than a scanned image.",
        })

    formatting_score = round(max(0.0, min(100.0, formatting_score)), 1)
    readability_score = round(max(0.0, min(100.0, readability_score)), 1)
    structure_score = round(max(0.0, min(100.0, structure_score)), 1)
    completeness_score = round(max(0.0, min(100.0, completeness_score)), 1)

    overall_quality = round(
        0.25 * formatting_score
        + 0.25 * readability_score
        + 0.25 * structure_score
        + 0.25 * completeness_score,
        1,
    )

    return {
        "overall_quality_score": overall_quality,
        "formatting_score": formatting_score,
        "readability_score": readability_score,
        "structure_score": structure_score,
        "completeness_score": completeness_score,
        "page_count": doc.page_count,
        "word_count": doc.word_count,
        "estimated_columns": doc.estimated_columns,
        "present_sections": present_core,
        "missing_sections": missing_core,
        "layout_notes": doc.layout_notes,
        "issues": issues,
    }
