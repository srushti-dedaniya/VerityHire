"""Resume document model storing metadata, private storage ref, and parsed structure."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
import uuid

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connections.postgres import Base

if TYPE_CHECKING:
    from app.models.candidate_match import CandidateAnalysis
    from app.models.resume_analysis import Analysis
    from app.models.resume_issue import ResumeIssue
    from app.models.user import User


class Resume(Base):
    """Uploaded PDF/DOCX resume kept strictly private behind storage abstraction."""

    __tablename__ = "resumes"
    __table_args__ = (
        Index("ix_resumes_user_hash", "user_id", "file_hash"),
        Index("ix_resumes_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    file_type: Mapped[str] = mapped_column(String(20), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    parsing_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="pending", index=True
    )
    parsing_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    parsed_data: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    owner: Mapped["User"] = relationship()
    analyses: Mapped[list["Analysis"]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
    )
    issues: Mapped[list["ResumeIssue"]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
    )
    candidate_entries: Mapped[list["CandidateAnalysis"]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
    )
