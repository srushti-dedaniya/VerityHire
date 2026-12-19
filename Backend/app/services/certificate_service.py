"""Certificate upload, metadata extraction, and honest verification status service."""

from pathlib import Path
import re
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.ai_engine.skill_taxonomy import extract_skills_from_text, flatten_skills
from app.core.config import get_settings
from app.evidence_verification.deployment_checker import validate_safe_external_url
from app.models.project_certificate_evidence import CertificateEvidence
from app.models.user import User
from app.resume_parser.pdf_parser import extract_pdf

_ALLOWED_CERT_EXT = {".pdf", ".png", ".jpg", ".jpeg"}
_CERT_ID_RE = re.compile(r"(?:certificate\s*(?:id|no|number)|credential\s*id)[:\s#]*([A-Za-z0-9\-_]{5,40})", re.I)


def _save_certificate_bytes(content: bytes, filename: str | None) -> tuple[str, str]:
    settings = get_settings()
    max_bytes = settings.max_certificate_size_mb * 1024 * 1024
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Certificate file is empty.")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Certificate exceeds {settings.max_certificate_size_mb} MB limit.",
        )

    ext = Path(filename or "").suffix.lower()
    if ext not in _ALLOWED_CERT_EXT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF, PNG, JPG, and JPEG certificates are supported.",
        )

    # Validate magic bytes
    if ext == ".pdf" and not content[:1024].lstrip().startswith(b"%PDF-"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid PDF file signature.")
    if ext == ".png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid PNG file signature.")
    if ext in (".jpg", ".jpeg") and not content.startswith(b"\xff\xd8\xff"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JPEG file signature.")

    base_dir = Path(__file__).resolve().parents[2] / settings.storage_root_dir / "certificates"
    base_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    target = (base_dir / stored_name).resolve()
    if target.parent != base_dir.resolve():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid storage path.")
    target.write_bytes(content)
    return f"certificates/{stored_name}", ext.lstrip(".")


async def ingest_certificate(
    db: Session,
    user: User,
    *,
    upload: UploadFile,
    certificate_name: str,
    issuer: str | None = None,
    issue_date: str | None = None,
    expiry_date: str | None = None,
    verification_url: str | None = None,
    shared_with_hr: bool = False,
) -> CertificateEvidence:
    """Validate and save certificate privately with honest unconfirmed verification status."""
    settings = get_settings()
    content = await upload.read(settings.max_certificate_size_mb * 1024 * 1024 + 1)
    storage_path, file_type = _save_certificate_bytes(content, upload.filename)

    safe_url = None
    ver_status = "document_uploaded_unconfirmed"
    if verification_url and verification_url.strip():
        try:
            safe_url = validate_safe_external_url(verification_url.strip())
            ver_status = "verification_url_available_unconfirmed"
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    extracted_text = ""
    cert_id = None
    if file_type == "pdf":
        try:
            doc = extract_pdf(content)
            extracted_text = doc.text[:6000]
            id_match = _CERT_ID_RE.search(extracted_text)
            if id_match:
                cert_id = id_match.group(1)
        except Exception:
            extracted_text = ""

    skills = flatten_skills(extract_skills_from_text(" ".join([certificate_name, issuer or "", extracted_text])))

    cert = CertificateEvidence(
        user_id=user.id,
        certificate_name=certificate_name.strip(),
        issuer=issuer.strip() if issuer else None,
        certificate_id=cert_id,
        issue_date=issue_date.strip() if issue_date else None,
        expiry_date=expiry_date.strip() if expiry_date else None,
        verification_url=safe_url,
        storage_path=storage_path,
        extracted_text=extracted_text or None,
        verification_status=ver_status,
        related_skills=skills,
        shared_with_hr=shared_with_hr,
    )
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return cert
