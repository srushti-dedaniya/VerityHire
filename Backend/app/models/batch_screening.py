"""BatchScreening model tracking HR multi-resume screening sessions."""

from datetime import datetime
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connections.postgres import Base

if TYPE_CHECKING:
    from app.models.candidate_match import CandidateAnalysis
    from app.models.job import JobDescription
    from app.models.user import User


class BatchScreening(Base):
    """Recruiter batch screening session processing up to max_batch_resumes against one JD."""

    __tablename__ = "batch_screenings"
    __table_args__ = (
        Index("ix_batch_screenings_recruiter_created", "recruiter_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    recruiter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_description_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="created", index=True
    )
    total_resumes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed_resumes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_resumes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    recruiter: Mapped["User"] = relationship()
    job_description: Mapped["JobDescription"] = relationship(back_populates="batches")
    candidates: Mapped[list["CandidateAnalysis"]] = relationship(
        back_populates="batch",
        cascade="all, delete-orphan",
    )
