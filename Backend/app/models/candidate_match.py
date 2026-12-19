"""CandidateAnalysis model joining an HR BatchScreening to a Resume and Analysis."""

from datetime import datetime
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connections.postgres import Base

if TYPE_CHECKING:
    from app.models.batch_screening import BatchScreening
    from app.models.resume import Resume
    from app.models.resume_analysis import Analysis


class CandidateAnalysis(Base):
    """Candidate record inside an HR batch screening session."""

    __tablename__ = "candidate_analyses"
    __table_args__ = (
        Index("ix_candidate_analyses_batch_status", "batch_id", "processing_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    batch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("batch_screenings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    candidate_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    candidate_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    processing_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="pending", index=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    batch: Mapped["BatchScreening"] = relationship(back_populates="candidates")
    resume: Mapped["Resume"] = relationship(back_populates="candidate_entries")
    analysis: Mapped["Analysis | None"] = relationship()
