"""Configurable private file storage abstraction (local filesystem now, S3-ready).

Security guarantees:
- Validates extension, MIME type, magic-byte file signature, and max file size.
- Rejects path traversal and never uses browser-supplied filenames on disk.
- Stores files outside the public frontend directory under UUID filenames.
- Computes SHA-256 digest for duplicate detection and integrity tracking.
"""

from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import uuid
import zipfile
import io

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_MIME_TYPES = {
    ".pdf": {"application/pdf", "application/x-pdf", "application/octet-stream"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/zip",
        "application/octet-stream",
    },
}
PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"

# Reject suspicious embedded scripts/executables inside PDFs or DOCX archives
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._ -]+")


@dataclass(frozen=True)
class StoredFile:
    original_filename: str
    stored_filename: str
    file_type: str  # "pdf" | "docx"
    file_size: int
    file_hash: str
    storage_path: str


def sanitize_display_filename(filename: str | None) -> str:
    """Return a safe display-only filename stripped of directory components."""
    raw = Path(filename or "resume").name
    cleaned = _SAFE_FILENAME_RE.sub("_", raw).strip(" .")
    return cleaned[:200] or "resume"


def validate_document_bytes(content: bytes, filename: str | None, content_type: str | None) -> tuple[str, str]:
    """Validate extension, size, MIME type, magic signature, and basic safety."""
    settings = get_settings()
    max_bytes = settings.max_resume_size_mb * 1024 * 1024

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {settings.max_resume_size_mb} MB.",
        )

    safe_name = sanitize_display_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Only PDF and DOCX files are accepted.",
        )

    normalized_mime = (content_type or "").split(";")[0].strip().lower()
    if normalized_mime and normalized_mime not in ALLOWED_MIME_TYPES[ext]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File MIME type does not match the allowed document format.",
        )

    if ext == ".pdf":
        # PDF header must appear at start (allow leading whitespace per PDF spec tolerance)
        if not content[:1024].lstrip().startswith(PDF_MAGIC):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid PDF file signature. The file appears corrupted or disguised.",
            )
        # Lightweight check against active JS launch actions in uploaded PDFs
        lower_head = content[:250_000].lower()
        if b"/launch" in lower_head and b"/javascript" in lower_head:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="PDF contains disallowed active launch/script content.",
            )
        return safe_name, "pdf"

    # DOCX must be a valid ZIP archive containing Word OOXML parts and no macros
    if not content.startswith(ZIP_MAGIC):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid DOCX file signature. The file appears corrupted or disguised.",
        )
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            names = zf.namelist()
            # Protect against zip bombs
            total_uncompressed = sum(info.file_size for info in zf.infolist())
            if total_uncompressed > max_bytes * 10:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="DOCX archive expands beyond safe processing limits.",
                )
            if "word/document.xml" not in names:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid DOCX structure: missing word/document.xml.",
                )
            if any(name.lower().endswith(("vbaproject.bin", ".exe", ".js", ".bat")) for name in names):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="DOCX archive contains disallowed executable or macro content.",
                )
    except zipfile.BadZipFile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Corrupted DOCX archive could not be opened.",
        )

    return safe_name, "docx"


class LocalStorageBackend:
    """Private local disk storage scoped strictly inside Backend/storage/resumes."""

    def __init__(self) -> None:
        settings = get_settings()
        base_dir = Path(__file__).resolve().parents[2]
        self.root = (base_dir / settings.storage_root_dir / "resumes").resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _safe_resolve(self, relative_name: str) -> Path:
        target = (self.root / Path(relative_name).name).resolve()
        if target.parent != self.root:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid storage path reference.",
            )
        return target

    def save(self, content: bytes, original_filename: str | None, content_type: str | None) -> StoredFile:
        safe_name, file_type = validate_document_bytes(content, original_filename, content_type)
        file_hash = hashlib.sha256(content).hexdigest()
        stored_filename = f"{uuid.uuid4().hex}.{file_type}"
        target_path = self._safe_resolve(stored_filename)
        target_path.write_bytes(content)
        return StoredFile(
            original_filename=safe_name,
            stored_filename=stored_filename,
            file_type=file_type,
            file_size=len(content),
            file_hash=file_hash,
            storage_path=f"resumes/{stored_filename}",
        )

    def read(self, storage_path: str) -> bytes:
        target_path = self._safe_resolve(storage_path)
        if not target_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Stored resume file was not found.",
            )
        return target_path.read_bytes()

    def delete(self, storage_path: str) -> None:
        target_path = self._safe_resolve(storage_path)
        if target_path.exists():
            target_path.unlink(missing_ok=True)


class S3StorageBackend:
    """S3-compatible private object storage adapter (requires boto3 + S3_BUCKET in prod)."""

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.s3_bucket:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="S3 storage backend selected but S3_BUCKET is not configured.",
            )
        try:
            import boto3  # type: ignore[import-not-found]
        except ImportError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="S3 storage requires optional dependency 'boto3'.",
            ) from exc
        self.bucket = settings.s3_bucket
        self.expire_seconds = settings.s3_signed_url_expire_seconds
        self.client = boto3.client(
            "s3",
            region_name=settings.s3_region or None,
            endpoint_url=settings.s3_endpoint_url or None,
        )

    def save(self, content: bytes, original_filename: str | None, content_type: str | None) -> StoredFile:
        safe_name, file_type = validate_document_bytes(content, original_filename, content_type)
        file_hash = hashlib.sha256(content).hexdigest()
        stored_filename = f"{uuid.uuid4().hex}.{file_type}"
        key = f"resumes/{stored_filename}"
        self.client.put_object(Bucket=self.bucket, Key=key, Body=content)
        return StoredFile(
            original_filename=safe_name,
            stored_filename=stored_filename,
            file_type=file_type,
            file_size=len(content),
            file_hash=file_hash,
            storage_path=key,
        )

    def read(self, storage_path: str) -> bytes:
        resp = self.client.get_object(Bucket=self.bucket, Key=storage_path)
        return resp["Body"].read()

    def generate_signed_url(self, storage_path: str) -> str:
        """Return a short-lived pre-signed GET URL for authorized private downloads."""
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": storage_path},
            ExpiresIn=self.expire_seconds,
        )

    def delete(self, storage_path: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=storage_path)


_storage_instance: LocalStorageBackend | S3StorageBackend | None = None


def get_storage() -> LocalStorageBackend | S3StorageBackend:
    """Return configured private storage backend instance (local dev or S3 prod)."""
    global _storage_instance
    settings = get_settings()
    if _storage_instance is None:
        if settings.storage_backend == "s3":
            _storage_instance = S3StorageBackend()
        else:
            _storage_instance = LocalStorageBackend()
    return _storage_instance


async def read_upload_safely(upload: UploadFile) -> bytes:
    """Read an uploaded file enforcing max_resume_size_mb + 1 byte guard."""
    settings = get_settings()
    limit = settings.max_resume_size_mb * 1024 * 1024
    data = await upload.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {settings.max_resume_size_mb} MB.",
        )
    return data
