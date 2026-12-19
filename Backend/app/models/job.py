"""JobDescription model storing raw JDs and structured requirement extraction."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
import uuid

from sqlalchemy import DateTime, ForeignKey, Index, JSON, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connections.postgres import Base

if TYPE_CHECKING:
    from app.models.batch_screening import BatchScreening
    from app.models.resume_analysis import Analysis
    from app.models.user import User


class JobDescription(Base):
    """Structured job description owned by a student (target JD) or HR recruiter."""

    __tablename__ = "job_descriptions"
    __table_args__ = (
        Index("ix_job_descriptions_owner_created", "owner_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(250), nullable=False, index=True)
    company_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    raw_description: Mapped[str] = mapped_column(Text, nullable=False)
    parsed_requirements: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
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
        back_populates="job_description",
        cascade="all, delete-orphan",
    )
    batches: Mapped[list["BatchScreening"]] = relationship(
        back_populates="job_description",
        cascade="all, delete-orphan",
    )
