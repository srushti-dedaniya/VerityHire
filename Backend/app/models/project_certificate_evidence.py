"""Phase C models for Project URL verification and Certificate evidence."""

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, JSON, String, Text, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connections.postgres import Base


class ProjectEvidence(Base):
    """Submitted project/portfolio/demo URL and SSRF-safe verification snapshot."""

    __tablename__ = "project_evidences"
    __table_args__ = (
        Index("ix_project_evidences_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    repository_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("verified_repositories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    project_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    project_url: Mapped[str] = mapped_column(String(500), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False, default="live_project")
    extracted_information: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    verification_status: Mapped[str] = mapped_column(String(60), nullable=False, default="verification_unavailable")
    shared_with_hr: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class CertificateEvidence(Base):
    """Uploaded certificate metadata and honest issuer-verification status."""

    __tablename__ = "certificate_evidences"
    __table_args__ = (
        Index("ix_certificate_evidences_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    certificate_name: Mapped[str] = mapped_column(String(250), nullable=False)
    issuer: Mapped[str | None] = mapped_column(String(200), nullable=True)
    certificate_id: Mapped[str | None] = mapped_column(String(150), nullable=True)
    issue_date: Mapped[str | None] = mapped_column(String(50), nullable=True)
    expiry_date: Mapped[str | None] = mapped_column(String(50), nullable=True)
    verification_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    storage_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(80), nullable=False, default="document_uploaded_unconfirmed"
    )
    related_skills: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    shared_with_hr: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
