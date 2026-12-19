"""Phase D models for Coding Assessments, Questions, Encrypted Test Cases, and Assignments."""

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


class Assessment(Base):
    """HR-created coding assessment definition."""

    __tablename__ = "assessments"
    __table_args__ = (
        Index("ix_assessments_recruiter_status", "recruiter_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    recruiter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_description_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    job_role: Mapped[str | None] = mapped_column(String(200), nullable=True)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False, default="medium")
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    allowed_languages: Mapped[list[str]] = mapped_column(
        JSON, nullable=False, default=lambda: ["python", "javascript", "java", "cpp"]
    )
    categories: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    max_marks: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)
    passing_marks: Mapped[float] = mapped_column(Float, nullable=False, default=50.0)
    negative_marking: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    require_camera_consent: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft", index=True)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    questions: Mapped[list["AssessmentQuestion"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )
    assignments: Mapped[list["AssessmentAssignment"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )


class AssessmentQuestion(Base):
    """Coding or problem-solving question belonging to an Assessment."""

    __tablename__ = "assessment_questions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_type: Mapped[str] = mapped_column(String(40), nullable=False, default="coding")
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="Problem Solving")
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    input_format: Mapped[str | None] = mapped_column(Text, nullable=True)
    output_format: Mapped[str | None] = mapped_column(Text, nullable=True)
    constraints: Mapped[str | None] = mapped_column(Text, nullable=True)
    sample_input: Mapped[str | None] = mapped_column(Text, nullable=True)
    sample_output: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False, default="medium")
    marks: Mapped[float] = mapped_column(Float, nullable=False, default=25.0)
    evaluation_config: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    is_ai_suggested: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    hr_reviewed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )

    assessment: Mapped["Assessment"] = relationship(back_populates="questions")
    test_cases: Mapped[list["AssessmentTestCase"]] = relationship(
        back_populates="question", cascade="all, delete-orphan"
    )


class AssessmentTestCase(Base):
    """Test case with Fernet-encrypted input & expected output (hidden ones NEVER leave backend)."""

    __tablename__ = "assessment_test_cases"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assessment_questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    encrypted_input: Mapped[str] = mapped_column(Text, nullable=False)
    encrypted_expected_output: Mapped[str] = mapped_column(Text, nullable=False)
    is_hidden: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )

    question: Mapped["AssessmentQuestion"] = relationship(back_populates="test_cases")


class AssessmentAssignment(Base):
    """Links an Assessment to a specific Student with deadline and status."""

    __tablename__ = "assessment_assignments"
    __table_args__ = (
        UniqueConstraint("assessment_id", "student_id", name="uq_assessment_student"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="assigned", index=True)
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    assessment: Mapped["Assessment"] = relationship(back_populates="assignments")
    session: Mapped["AssessmentSession | None"] = relationship(
        back_populates="assignment", uselist=False, cascade="all, delete-orphan"
    )


class AssessmentSession(Base):
    """Active/completed student attempt tied to explicit monitoring consent."""

    __tablename__ = "assessment_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("assessment_assignments.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    session_status: Mapped[str] = mapped_column(String(40), nullable=False, default="in_progress")
    consent_status: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    total_marks_obtained: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    assignment: Mapped["AssessmentAssignment"] = relationship(back_populates="session")
