"""SkillEvidence model capturing explainable proof for each matched or missing skill."""

from typing import TYPE_CHECKING
import uuid

from sqlalchemy import Float, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connections.postgres import Base

if TYPE_CHECKING:
    from app.models.resume_analysis import Analysis


class SkillEvidence(Base):
    """Granular evidence link between a JD skill requirement and resume text."""

    __tablename__ = "skill_evidences"
    __table_args__ = (
        Index("ix_skill_evidences_analysis_status", "analysis_id", "match_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    requirement_type: Mapped[str] = mapped_column(String(30), nullable=False)  # mandatory | preferred | optional
    evidence_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    resume_section: Mapped[str | None] = mapped_column(String(80), nullable=True)
    # supported | mentioned | external_verification_pending | not_found
    match_status: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    score_contribution: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    analysis: Mapped["Analysis"] = relationship(back_populates="skill_evidence")
