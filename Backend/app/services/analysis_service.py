"""Core resume upload, parsing, and student analysis orchestration services."""

from typing import Any
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai_engine.resume_improvement import generate_improvement_suggestions
from app.matching_engine.scoring import evaluate_match
from app.models.job import JobDescription
from app.models.resume import Resume
from app.models.resume_analysis import Analysis
from app.models.resume_issue import ResumeIssue
from app.models.skill_evidence import SkillEvidence
from app.models.user import User
from app.resume_parser.layout_analyzer import analyze_resume_layout
from app.resume_parser.parser_factory import parse_document
from app.resume_parser.pdf_parser import ExtractedDocument
from app.resume_parser.text_extractor import extract_structured_resume
from app.services.audit_service import record_audit_event
from app.services.storage_service import get_storage, read_upload_safely


async def ingest_and_parse_resume(
    db: Session,
    owner: User,
    upload: UploadFile,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[Resume, bool]:
    """Securely validate, store, deduplicate by SHA-256, and parse a resume file."""
    content = await read_upload_safely(upload)
    storage = get_storage()
    stored = storage.save(content, upload.filename, upload.content_type)

    # Check duplicate upload by the same owner using SHA-256
    dup_stmt = select(Resume).where(
        Resume.user_id == owner.id,
        Resume.file_hash == stored.file_hash,
    )
    existing = db.execute(dup_stmt).scalar_one_or_none()
    if existing is not None:
        # Remove newly written duplicate physical file cleanly
        storage.delete(stored.storage_path)
        return existing, True

    resume = Resume(
        user_id=owner.id,
        original_filename=stored.original_filename,
        stored_filename=stored.stored_filename,
        file_type=stored.file_type,
        file_size=stored.file_size,
        file_hash=stored.file_hash,
        storage_path=stored.storage_path,
        parsing_status="processing",
    )
    db.add(resume)
    db.flush()

    try:
        doc = parse_document(content, stored.file_type)
        structured = extract_structured_resume(doc)
        layout = analyze_resume_layout(doc, structured["sections"], structured["personal_info"])
        structured["layout_analysis"] = layout

        resume.extracted_text = doc.text
        resume.parsed_data = structured
        if doc.is_scanned_suspect:
            resume.parsing_status = "ocr_required"
            resume.parsing_error = (
                "Insufficient selectable text extracted. The document appears scanned or image-based; "
                "upload a text-selectable PDF/DOCX or enable optional OCR."
            )
        else:
            resume.parsing_status = "parsed"
            resume.parsing_error = None
    except Exception as exc:
        resume.parsing_status = "failed"
        resume.parsing_error = f"Document parsing failed: {type(exc).__name__}"

    record_audit_event(
        db,
        event_type="resume.upload",
        user_id=owner.id,
        resource="resumes",
        status=resume.parsing_status,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"file_type": stored.file_type, "file_size": stored.file_size},
    )
    db.commit()
    db.refresh(resume)
    return resume, False


def _reconstruct_quality_analysis(resume: Resume) -> dict[str, Any]:
    parsed = resume.parsed_data or {}
    cached = parsed.get("layout_analysis")
    if isinstance(cached, dict):
        return cached
    doc = ExtractedDocument(
        text=resume.extracted_text or "",
        page_count=int(parsed.get("page_count", 1)),
        links=list(parsed.get("links", [])),
        word_count=int(parsed.get("word_count", 0)),
        is_scanned_suspect=bool(parsed.get("is_scanned_suspect", False)),
    )
    return analyze_resume_layout(doc, parsed.get("sections", {}), parsed.get("personal_info", {}))


def run_resume_jd_analysis(
    db: Session,
    *,
    resume: Resume,
    job_description: JobDescription,
    owner_user_id: UUID,
) -> Analysis:
    """Execute the shared hybrid AI matching engine and persist Analysis + Evidence + Issues."""
    if resume.parsing_status == "failed":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=resume.parsing_error or "Resume could not be parsed.",
        )

    parsed_resume = resume.parsed_data or {}
    parsed_jd = job_description.parsed_requirements or {}
    quality = _reconstruct_quality_analysis(resume)
    result = evaluate_match(parsed_resume, parsed_jd, quality)
    suggestions = generate_improvement_suggestions(parsed_resume, result["skill_evidence"], quality)

    # Embed quality breakdown inside score_breakdown for single-fetch result rendering
    breakdown = dict(result["score_breakdown"])
    breakdown["quality"] = {
        "overall_quality_score": quality.get("overall_quality_score", 0.0),
        "formatting_score": quality.get("formatting_score", 0.0),
        "readability_score": quality.get("readability_score", 0.0),
        "structure_score": quality.get("structure_score", 0.0),
        "completeness_score": quality.get("completeness_score", 0.0),
        "page_count": quality.get("page_count", 1),
        "word_count": quality.get("word_count", 0),
        "estimated_columns": quality.get("estimated_columns", 1),
        "present_sections": quality.get("present_sections", []),
        "missing_sections": quality.get("missing_sections", []),
        "layout_notes": quality.get("layout_notes", []),
    }

    analysis = Analysis(
        resume_id=resume.id,
        job_description_id=job_description.id,
        user_id=owner_user_id,
        match_score=result["match_score"],
        resume_quality_score=result["resume_quality_score"],
        evidence_coverage_score=result["evidence_coverage_score"],
        score_breakdown=breakdown,
        strengths=result["strengths"],
        weaknesses=result["weaknesses"],
        recommendations=suggestions,
        processing_status="ocr_required" if resume.parsing_status == "ocr_required" else "completed",
        model_version=result["model_version"],
    )
    db.add(analysis)
    db.flush()

    for ev in result["skill_evidence"]:
        db.add(
            SkillEvidence(
                analysis_id=analysis.id,
                skill_name=ev["skill_name"],
                requirement_type=ev["requirement_type"],
                evidence_text=ev["evidence_text"],
                resume_section=ev["resume_section"],
                match_status=ev["match_status"],
                confidence=ev["confidence"],
                score_contribution=ev["score_contribution"],
                explanation=ev["explanation"],
            )
        )

    for iss in quality.get("issues", []):
        db.add(
            ResumeIssue(
                resume_id=resume.id,
                analysis_id=analysis.id,
                issue_type=iss["issue_type"],
                severity=iss["severity"],
                description=iss["description"],
                suggested_improvement=iss["suggested_improvement"],
            )
        )

    db.commit()
    db.refresh(analysis)
    return analysis


def serialize_analysis_detail(analysis: Analysis, resume: Resume, jd: JobDescription) -> dict[str, Any]:
    """Serialize full explainable analysis response including evidence and issues."""
    parsed = resume.parsed_data or {}
    personal = parsed.get("personal_info", {})
    return {
        "id": str(analysis.id),
        "resume_id": str(analysis.resume_id),
        "job_description_id": str(analysis.job_description_id),
        "resume_filename": resume.original_filename,
        "candidate_name": personal.get("full_name") or resume.original_filename.rsplit(".", 1)[0],
        "candidate_email": personal.get("email"),
        "job_title": jd.title,
        "company_name": jd.company_name,
        "match_score": analysis.match_score,
        "resume_quality_score": analysis.resume_quality_score,
        "evidence_coverage_score": analysis.evidence_coverage_score,
        "score_breakdown": analysis.score_breakdown,
        "strengths": analysis.strengths,
        "weaknesses": analysis.weaknesses,
        "recommendations": analysis.recommendations,
        "processing_status": analysis.processing_status,
        "model_version": analysis.model_version,
        "created_at": analysis.created_at.isoformat(),
        "parsed_resume_summary": {
            "personal_info": personal,
            "skills": parsed.get("skills", {}),
            "education": parsed.get("education", []),
            "experience": parsed.get("experience", []),
            "projects": parsed.get("projects", []),
            "certifications": parsed.get("certifications", []),
            "achievements": parsed.get("achievements", []),
            "extraction_confidence": parsed.get("extraction_confidence", 0.0),
            "is_scanned_suspect": parsed.get("is_scanned_suspect", False),
        },
        "parsed_jd": jd.parsed_requirements or {},
        "skill_evidence": [
            {
                "id": str(ev.id),
                "skill_name": ev.skill_name,
                "requirement_type": ev.requirement_type,
                "evidence_text": ev.evidence_text,
                "resume_section": ev.resume_section,
                "match_status": ev.match_status,
                "confidence": ev.confidence,
                "score_contribution": ev.score_contribution,
                "explanation": ev.explanation,
            }
            for ev in analysis.skill_evidence
        ],
        "issues": [
            {
                "id": str(iss.id),
                "issue_type": iss.issue_type,
                "severity": iss.severity,
                "description": iss.description,
                "suggested_improvement": iss.suggested_improvement,
            }
            for iss in analysis.issues
        ],
    }
