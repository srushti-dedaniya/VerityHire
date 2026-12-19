"""Phase C models for Skill Gap Intelligence."""

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import DateTime, ForeignKey, Index, JSON, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connections.postgres import Base


class SkillGapAnalysis(Base):
    """Structured skill-gap comparison linking a student's analysis/resume to a target JD."""

    __tablename__ = "skill_gap_analyses"
    __table_args__ = (
        Index("ix_skill_gap_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_description_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("analyses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    target_role: Mapped[str] = mapped_column(String(200), nullable=False)
    required_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    demonstrated_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    partially_matched_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    missing_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    additional_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    summary_stats: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
