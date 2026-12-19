"""Phase G models for AI JD generation, platform registry, encrypted OAuth connections,
multi-platform job distribution, immutable posting history, and application source tracking.
"""

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connections.postgres import Base


class JobDescriptionGeneration(Base):
    """Stores natural-language HR prompt and AI-generated structured job description drafts."""

    __tablename__ = "job_description_generations"
    __table_args__ = (
        Index("ix_jd_gen_recruiter_created", "recruiter_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    recruiter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_posting_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_postings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)
    structured_jd: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    skill_analysis: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    missing_fields: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    follow_up_questions: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    alternative_titles: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    screening_questions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    provider_used: Mapped[str] = mapped_column(String(60), nullable=False, default="verityhire-jd-engine-v1")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class RecruitmentPlatform(Base):
    """Configurable registry of recruitment platforms with honest capability flags."""

    __tablename__ = "recruitment_platforms"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    official_posting_url: Mapped[str] = mapped_column(String(500), nullable=False)
    target_audience: Mapped[str] = mapped_column(String(300), nullable=False)
    suitable_job_types: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    suitable_experience_levels: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    publishing_method: Mapped[str] = mapped_column(String(40), nullable=False, default="manual_assisted")
    supports_oauth: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    supports_direct_api: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    supports_updates: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    supports_close: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    api_eligibility_note: Mapped[str] = mapped_column(Text, nullable=False)
    char_limit_description: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class HRPlatformConnection(Base):
    """Per-recruiter OAuth connection storing only Fernet-encrypted credentials."""

    __tablename__ = "hr_platform_connections"
    __table_args__ = (
        UniqueConstraint("recruiter_id", "platform_slug", name="uq_hr_platform_conn"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    recruiter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    platform_slug: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    account_label: Mapped[str | None] = mapped_column(String(200), nullable=True)
    encrypted_access_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    encrypted_refresh_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    scopes: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="disconnected")
    connected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class JobDistributionRecommendation(Base):
    """Explainable AI platform recommendations saved per job posting."""

    __tablename__ = "job_distribution_recommendations"
    __table_args__ = (
        UniqueConstraint("job_id", "platform_slug", name="uq_job_dist_rec"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_postings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    platform_slug: Mapped[str] = mapped_column(String(50), nullable=False)
    relevance_score: Mapped[float] = mapped_column(Float, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    scoring_factors: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ExternalJobPosting(Base):
    """Tracks external distribution status and formatted draft for each (job, platform)."""

    __tablename__ = "external_job_postings"
    __table_args__ = (
        UniqueConstraint("job_id", "platform_slug", name="uq_external_job_platform"),
        Index("ix_ext_job_recruiter_status", "recruiter_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_postings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recruiter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    platform_slug: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    publishing_method: Mapped[str] = mapped_column(String(40), nullable=False, default="manual_assisted")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="manual_publishing_required", index=True)
    formatted_title: Mapped[str] = mapped_column(String(300), nullable=False)
    formatted_description: Mapped[str] = mapped_column(Text, nullable=False)
    external_posting_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    external_posting_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    confirmed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    history: Mapped[list["ExternalPostingHistory"]] = relationship(
        back_populates="posting",
        cascade="all, delete-orphan",
        order_by="ExternalPostingHistory.created_at",
    )


class ExternalPostingHistory(Base):
    """Immutable audit trail for external distribution events."""

    __tablename__ = "external_posting_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    posting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("external_job_postings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    new_status: Mapped[str] = mapped_column(String(40), nullable=False)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    posting: Mapped["ExternalJobPosting"] = relationship(back_populates="history")


class ExternalApplicationSource(Base):
    """Tracks which external platform referred a Phase E JobApplication."""

    __tablename__ = "external_application_sources"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_applications.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    source_platform: Mapped[str] = mapped_column(String(50), nullable=False, default="verityhire", index=True)
    external_application_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
