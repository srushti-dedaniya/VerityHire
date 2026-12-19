"""Resume-to-JD Analysis model storing separate compatibility, quality, and evidence scores."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Index, JSON, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connections.postgres import Base

if TYPE_CHECKING:
    from app.models.job import JobDescription
    from app.models.resume import Resume
    from app.models.resume_issue import ResumeIssue
    from app.models.skill_evidence import SkillEvidence


class Analysis(Base):
    """Explainable AI analysis linking one Resume and one JobDescription."""

    __tablename__ = "analyses"
    __table_args__ = (
        Index("ix_analyses_user_created", "user_id", "created_at"),
        Index("ix_analyses_resume_jd", "resume_id", "job_description_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_description_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Three distinct scores (never collapsed into one misleading number)
    match_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    resume_quality_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    evidence_coverage_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    score_breakdown: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    strengths: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    weaknesses: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    recommendations: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    processing_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="pending", index=True
    )
    model_version: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    resume: Mapped["Resume"] = relationship(back_populates="analyses")
    job_description: Mapped["JobDescription"] = relationship(back_populates="analyses")
    skill_evidence: Mapped[list["SkillEvidence"]] = relationship(
        back_populates="analysis",
        cascade="all, delete-orphan",
    )
    issues: Mapped[list["ResumeIssue"]] = relationship(
        back_populates="analysis",
        cascade="all, delete-orphan",
    )
