"""Phase D models for Code Submissions, Test Case Results, and Integrity Events."""

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connections.postgres import Base


class CodeSubmission(Base):
    """Candidate code submission referencing private code storage (never executed on host)."""

    __tablename__ = "code_submissions"
    __table_args__ = (
        Index("ix_code_submissions_session_question", "session_id", "question_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assessment_questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    programming_language: Mapped[str] = mapped_column(String(40), nullable=False)
    source_code_reference: Mapped[str] = mapped_column(String(500), nullable=False)
    execution_status: Mapped[str] = mapped_column(String(60), nullable=False, default="pending")
    marks_obtained: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    passed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    qualitative_feedback: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    test_results: Mapped[list["TestCaseResult"]] = relationship(
        back_populates="submission", cascade="all, delete-orphan"
    )


class TestCaseResult(Base):
    """Per-test-case execution outcome (hidden test inputs/outputs never returned to student)."""

    __tablename__ = "test_case_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    submission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("code_submissions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    test_case_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assessment_test_cases.id", ondelete="CASCADE"), nullable=False
    )
    result_status: Mapped[str] = mapped_column(String(60), nullable=False)
    execution_time_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    memory_usage_kb: Mapped[float | None] = mapped_column(Float, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    submission: Mapped["CodeSubmission"] = relationship(back_populates="test_results")


class AssessmentIntegrityEvent(Base):
    """Consent-based focus/permission/interruption event log (never labels cheating automatically)."""

    __tablename__ = "assessment_integrity_events"
    __table_args__ = (
        Index("ix_integrity_events_session_time", "session_id", "event_timestamp"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    event_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    event_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
