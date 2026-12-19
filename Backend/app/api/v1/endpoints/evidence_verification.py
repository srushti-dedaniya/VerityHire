"""Unified Project URL verification, Certificate evidence, and Evidence Dashboard APIs."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.dependencies import require_student
from app.database.connections.postgres import get_db_session
from app.evidence_verification.deployment_checker import validate_safe_external_url, verify_project_url
from app.models.github_evidence import VerifiedRepository
from app.models.project_certificate_evidence import CertificateEvidence, ProjectEvidence
from app.models.resume_analysis import Analysis
from app.models.user import User
from app.services.certificate_service import ingest_certificate

router = APIRouter(prefix="/evidence", tags=["Evidence Verification"])


class VerifyProjectURLRequest(BaseModel):
    project_url: str = Field(min_length=8, max_length=500)
    project_title: str | None = Field(default=None, max_length=200)
    source_type: str = Field(default="live_project", max_length=50)
    repository_id: str | None = None
    shared_with_hr: bool = False


class VerifyCertificateURLRequest(BaseModel):
    certificate_id: UUID
    verification_url: str = Field(min_length=8, max_length=500)


def _serialize_project(p: ProjectEvidence) -> dict[str, Any]:
    return {
        "id": str(p.id),
        "repository_id": str(p.repository_id) if p.repository_id else None,
        "project_title": p.project_title,
        "project_url": p.project_url,
        "source_type": p.source_type,
        "extracted_information": p.extracted_information,
        "verification_status": p.verification_status,
        "shared_with_hr": p.shared_with_hr,
        "created_at": p.created_at.isoformat(),
    }


def _serialize_certificate(c: CertificateEvidence) -> dict[str, Any]:
    return {
        "id": str(c.id),
        "certificate_name": c.certificate_name,
        "issuer": c.issuer,
        "certificate_id": c.certificate_id,
        "issue_date": c.issue_date,
        "expiry_date": c.expiry_date,
        "verification_url": c.verification_url,
        "verification_status": c.verification_status,
        "related_skills": c.related_skills,
        "shared_with_hr": c.shared_with_hr,
        "created_at": c.created_at.isoformat(),
    }


@router.post("/project/verify", status_code=status.HTTP_201_CREATED, summary="Safely verify a project URL with SSRF protection")
def verify_project(
    payload: VerifyProjectURLRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    try:
        result = verify_project_url(payload.project_url)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    repo_uuid = None
    if payload.repository_id:
        try:
            rid = UUID(payload.repository_id)
            repo = db.get(VerifiedRepository, rid)
            if repo and repo.user_id == current_user.id:
                repo_uuid = repo.id
        except ValueError:
            pass

    proj = ProjectEvidence(
        user_id=current_user.id,
        repository_id=repo_uuid,
        project_title=(payload.project_title or result.get("page_title") or payload.project_url)[:200],
        project_url=result["final_url"],
        source_type=payload.source_type,
        extracted_information=result,
        verification_status=result["verification_status"],
        shared_with_hr=payload.shared_with_hr,
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return _serialize_project(proj)


@router.get("/projects", summary="List submitted project URL verifications")
def list_projects(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(ProjectEvidence)
        .where(ProjectEvidence.user_id == current_user.id)
        .order_by(desc(ProjectEvidence.created_at))
    ).scalars().all()
    return [_serialize_project(p) for p in rows]


@router.get("/projects/{project_id}", summary="Get one project verification record (owner only)")
def get_project(
    project_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    proj = db.get(ProjectEvidence, project_id)
    if proj is None or proj.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project evidence not found.")
    return _serialize_project(proj)


@router.post("/certificates/upload", status_code=status.HTTP_201_CREATED, summary="Upload a certificate PDF/image for evidence tracking")
async def upload_certificate(
    file: UploadFile = File(...),
    certificate_name: str = Form(...),
    issuer: str | None = Form(default=None),
    issue_date: str | None = Form(default=None),
    expiry_date: str | None = Form(default=None),
    verification_url: str | None = Form(default=None),
    shared_with_hr: bool = Form(default=False),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    cert = await ingest_certificate(
        db,
        current_user,
        upload=file,
        certificate_name=certificate_name,
        issuer=issuer,
        issue_date=issue_date,
        expiry_date=expiry_date,
        verification_url=verification_url,
        shared_with_hr=shared_with_hr,
    )
    return _serialize_certificate(cert)


@router.post("/certificates/verify", summary="Attach or safely check a public certificate verification URL")
def verify_certificate_url(
    payload: VerifyCertificateURLRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    cert = db.get(CertificateEvidence, payload.certificate_id)
    if cert is None or cert.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificate not found.")
    try:
        safe_url = validate_safe_external_url(payload.verification_url)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    cert.verification_url = safe_url
    cert.verification_status = "verification_url_available_unconfirmed"
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return _serialize_certificate(cert)


@router.get("/certificates", summary="List uploaded certificates (owner only)")
def list_certificates(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(CertificateEvidence)
        .where(CertificateEvidence.user_id == current_user.id)
        .order_by(desc(CertificateEvidence.created_at))
    ).scalars().all()
    return [_serialize_certificate(c) for c in rows]


@router.get("/dashboard", summary="Unified evidence provenance dashboard for the authenticated student")
def get_unified_evidence_dashboard(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    items: list[dict[str, Any]] = []

    repos = db.execute(
        select(VerifiedRepository).where(VerifiedRepository.user_id == current_user.id)
    ).scalars().all()
    for r in repos:
        items.append({
            "id": str(r.id),
            "source": "github",
            "title": r.repository_name,
            "url": r.repository_url,
            "skills": r.detected_technologies,
            "status": r.verification_status,
            "summary": r.readme_summary or r.description or "Repository analyzed read-only.",
            "last_checked_at": r.last_checked_at.isoformat(),
            "shared_with_hr": r.shared_with_hr,
        })

    projects = db.execute(
        select(ProjectEvidence).where(ProjectEvidence.user_id == current_user.id)
    ).scalars().all()
    for p in projects:
        ext = p.extracted_information or {}
        items.append({
            "id": str(p.id),
            "source": "project",
            "title": p.project_title or p.project_url,
            "url": p.project_url,
            "skills": ext.get("detected_technologies", []),
            "status": p.verification_status,
            "summary": ext.get("page_description") or ext.get("note") or "",
            "last_checked_at": p.created_at.isoformat(),
            "shared_with_hr": p.shared_with_hr,
        })

    certs = db.execute(
        select(CertificateEvidence).where(CertificateEvidence.user_id == current_user.id)
    ).scalars().all()
    for c in certs:
        items.append({
            "id": str(c.id),
            "source": "certificate",
            "title": c.certificate_name,
            "url": c.verification_url,
            "skills": c.related_skills,
            "status": c.verification_status,
            "summary": f"Issuer: {c.issuer or 'Not specified'}",
            "last_checked_at": c.created_at.isoformat(),
            "shared_with_hr": c.shared_with_hr,
        })

    latest_analysis = db.execute(
        select(Analysis)
        .where(Analysis.user_id == current_user.id)
        .order_by(desc(Analysis.created_at))
        .limit(1)
    ).scalar_one_or_none()
    if latest_analysis:
        for ev in latest_analysis.skill_evidence:
            if ev.match_status != "not_found":
                items.append({
                    "id": str(ev.id),
                    "source": "resume",
                    "title": f"{ev.skill_name} ({ev.resume_section or 'resume'})",
                    "url": None,
                    "skills": [ev.skill_name],
                    "status": ev.match_status,
                    "summary": ev.evidence_text or "",
                    "last_checked_at": latest_analysis.created_at.isoformat(),
                    "shared_with_hr": False,
                })

    return {
        "total": len(items),
        "counts": {
            "github": len(repos),
            "project": len(projects),
            "certificate": len(certs),
            "resume": sum(1 for i in items if i["source"] == "resume"),
        },
        "items": items,
    }
