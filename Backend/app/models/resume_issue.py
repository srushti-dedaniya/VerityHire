"""ResumeIssue model recording formatting, clarity, and structure findings."""

from typing import TYPE_CHECKING
import uuid

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connections.postgres import Base

if TYPE_CHECKING:
    from app.models.resume import Resume
    from app.models.resume_analysis import Analysis


class ResumeIssue(Base):
    """Specific formatting, readability, completeness, or ATS-parsing issue."""

    __tablename__ = "resume_issues"
    __table_args__ = (
        Index("ix_resume_issues_analysis_severity", "analysis_id", "severity"),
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
    analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    issue_type: Mapped[str] = mapped_column(String(80), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)  # low | medium | high
    description: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_improvement: Mapped[str] = mapped_column(Text, nullable=False)

    resume: Mapped["Resume"] = relationship(back_populates="issues")
    analysis: Mapped["Analysis | None"] = relationship(back_populates="issues")
