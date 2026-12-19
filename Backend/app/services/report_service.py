"""Downloadable PDF analysis reports (ReportLab) and CSV screening exports."""

import csv
import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _esc(value: object) -> str:
    return (
        str(value if value is not None else "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def generate_analysis_pdf(
    *,
    title: str,
    candidate_name: str,
    job_title: str,
    match_score: float,
    quality_score: float,
    evidence_score: float,
    model_version: str,
    dimensions: dict[str, Any],
    skill_evidence: list[dict[str, Any]],
    strengths: list[str],
    weaknesses: list[str],
    issues: list[dict[str, Any]],
) -> bytes:
    """Render an editorial-toned VerityHire PDF analysis report in memory."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=44,
        rightMargin=44,
        topMargin=44,
        bottomMargin=44,
    )
    styles = getSampleStyleSheet()
    espresso = colors.HexColor("#29251F")
    terracotta = colors.HexColor("#A95635")
    teal = colors.HexColor("#174D49")
    ivory = colors.HexColor("#F2E9DC")
    beige = colors.HexColor("#E5D5C1")

    h1 = ParagraphStyle("VH1", parent=styles["Heading1"], textColor=espresso, fontSize=20, spaceAfter=4)
    h2 = ParagraphStyle("VH2", parent=styles["Heading2"], textColor=teal, fontSize=13, spaceBefore=14, spaceAfter=6)
    body = ParagraphStyle("VBody", parent=styles["Normal"], textColor=espresso, fontSize=9.5, leading=13)
    muted = ParagraphStyle("VMuted", parent=styles["Normal"], textColor=colors.HexColor("#655B4E"), fontSize=8.5, leading=11)

    story: list[Any] = [
        Paragraph("VerityHire", ParagraphStyle("Brand", parent=styles["Normal"], textColor=terracotta, fontSize=10, spaceAfter=2)),
        Paragraph(_esc(title), h1),
        Paragraph(f"Candidate: <b>{_esc(candidate_name)}</b> &nbsp;|&nbsp; Target Role: <b>{_esc(job_title)}</b>", body),
        Paragraph(f"Engine Version: {_esc(model_version)}", muted),
        Spacer(1, 12),
    ]

    # Separate 3 scores summary table
    score_data = [
        ["Job Compatibility", "Resume Quality", "Evidence Coverage"],
        [f"{match_score:.1f}%", f"{quality_score:.1f}%", f"{evidence_score:.1f}%"],
    ]
    st = Table(score_data, colWidths=[172, 172, 172])
    st.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), teal),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("BACKGROUND", (0, 1), (-1, 1), ivory),
            ("TEXTCOLOR", (0, 1), (-1, 1), espresso),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTSIZE", (0, 0), (-1, 0), 9.5),
            ("FONTSIZE", (0, 1), (-1, 1), 16),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, beige),
        ])
    )
    story.append(st)
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Note: Job Compatibility measures alignment between extracted resume text and JD requirements. "
        "It is NOT a hiring probability or verified external truth score.",
        muted,
    ))

    # Dimension breakdown
    story.append(Paragraph("Score Breakdown", h2))
    dim_rows = [["Dimension", "Score", "Eff. Weight", "Explanation"]]
    for name, info in dimensions.items():
        score_str = f"{info['score']:.1f}%" if info.get("applicable") and info.get("score") is not None else "N/A"
        weight_str = f"{info.get('effective_weight', 0) * 100:.0f}%" if info.get("applicable") else "—"
        dim_rows.append([
            name.title(),
            score_str,
            weight_str,
            Paragraph(_esc(info.get("explanation", "")), body),
        ])
    dt = Table(dim_rows, colWidths=[90, 56, 64, 306], repeatRows=1)
    dt.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), beige),
            ("GRID", (0, 0), (-1, -1), 0.4, beige),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("PADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(dt)

    # Strengths & Weaknesses
    if strengths:
        story.append(Paragraph("Key Strengths", h2))
        for item in strengths:
            story.append(Paragraph(f"• {_esc(item)}", body))
    if weaknesses:
        story.append(Paragraph("Gaps & Areas to Strengthen", h2))
        for item in weaknesses:
            story.append(Paragraph(f"• {_esc(item)}", body))

    # Evidence table
    if skill_evidence:
        story.append(Paragraph("Skill Evidence Mapping", h2))
        ev_rows = [["Skill", "Priority", "Status", "Section", "Resume Evidence"]]
        for ev in skill_evidence[:35]:
            ev_rows.append([
                _esc(ev.get("skill_name")),
                _esc(ev.get("requirement_type")),
                _esc(str(ev.get("match_status", "")).replace("_", " ")),
                _esc(ev.get("resume_section") or "—"),
                Paragraph(_esc((ev.get("evidence_text") or "Not found")[:160]), body),
            ])
        et = Table(ev_rows, colWidths=[80, 62, 82, 62, 230], repeatRows=1)
        et.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), teal),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, beige),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("PADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(et)

    if issues:
        story.append(Paragraph("Formatting & Structure Findings", h2))
        for iss in issues[:10]:
            story.append(
                Paragraph(
                    f"• <b>[{_esc(iss.get('severity', '')).upper()}]</b> {_esc(iss.get('description'))} — "
                    f"<i>{_esc(iss.get('suggested_improvement'))}</i>",
                    body,
                )
            )

    doc.build(story)
    return buf.getvalue()


def generate_screening_csv(rows: list[dict[str, Any]]) -> str:
    """Export HR batch screening rankings to CSV (no raw resume text or sensitive paths)."""
    output = io.StringIO()
    fieldnames = [
        "rank",
        "candidate_name",
        "candidate_email",
        "processing_status",
        "match_score",
        "resume_quality_score",
        "evidence_coverage_score",
        "skills_score",
        "experience_score",
        "mandatory_matched",
        "mandatory_total",
        "matched_skills",
        "missing_skills",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow({key: row.get(key, "") for key in fieldnames})
    return output.getvalue()
