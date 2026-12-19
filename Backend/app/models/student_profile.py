"""Student profile model linked 1-to-1 with User."""

from datetime import datetime
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connections.postgres import Base

if TYPE_CHECKING:
    from app.models.user import User


class StudentProfile(Base):
    """Academic and career profile information for a Student user."""

    __tablename__ = "student_profiles"
    __table_args__ = (
        CheckConstraint(
            "graduation_year IS NULL OR (graduation_year >= 1980 AND graduation_year <= 2040)",
            name="ck_student_profiles_graduation_year",
        ),
        CheckConstraint(
            "current_year IS NULL OR (current_year >= 1 AND current_year <= 8)",
            name="ck_student_profiles_current_year",
        ),
        CheckConstraint(
            "semester IS NULL OR (semester >= 1 AND semester <= 16)",
            name="ck_student_profiles_semester",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    university_name: Mapped[str | None] = mapped_column(String(250), nullable=True)
    college_name: Mapped[str | None] = mapped_column(String(250), nullable=True)
    degree: Mapped[str | None] = mapped_column(String(150), nullable=True)
    department: Mapped[str | None] = mapped_column(String(150), nullable=True)
    graduation_year: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    current_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    semester: Mapped[int | None] = mapped_column(Integer, nullable=True)
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    phone_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    github_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    portfolio_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user: Mapped["User"] = relationship(back_populates="student_profile")
