"""Update conftest truncation list to include Phase B tables."""

from collections.abc import Generator
import os

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://postgres@localhost:5432/verityhire_test",
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["ENVIRONMENT"] = "development"
os.environ["RATE_LIMIT_ENABLED"] = "false"

from fastapi.testclient import TestClient  # noqa: E402
import pytest  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.rate_limit import auth_rate_limiter  # noqa: E402
from app.database.connections.postgres import get_db_session  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402

get_settings.cache_clear()

engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True, future=True)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

TRUNCATE_TABLES = (
    "external_application_sources, external_posting_history, external_job_postings, "
    "job_distribution_recommendations, hr_platform_connections, job_description_generations, "
    "recruitment_platforms, "
    "offer_status_history, job_offers, notification_preferences, notifications, "
    "hr_application_notes, application_status_history, job_applications, saved_jobs, job_postings, "
    "candidate_assessment_summaries, interview_evaluations, interview_transcripts, "
    "interview_recordings, interview_questions, interview_consents, interview_participants, interviews, "
    "assessment_integrity_events, test_case_results, code_submissions, assessment_sessions, "
    "assessment_assignments, assessment_test_cases, assessment_questions, assessments, "
    "roadmap_progress, roadmap_tasks, roadmap_weeks, learning_roadmaps, "
    "certificate_evidences, project_evidences, verified_repositories, github_connections, "
    "oauth_states, skill_gap_analyses, "
    "skill_evidences, resume_issues, candidate_analyses, batch_screenings, analyses, "
    "job_descriptions, resumes, audit_logs, password_reset_tokens, refresh_tokens, "
    "user_sessions, student_profiles, recruiter_profiles, companies, users"
)


@pytest.fixture(scope="session", autouse=True)
def ensure_schema() -> Generator[None, None, None]:
    Base.metadata.create_all(bind=engine)
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_database() -> Generator[None, None, None]:
    auth_rate_limiter.reset()
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE TABLE {TRUNCATE_TABLES} RESTART IDENTITY CASCADE;"))
    yield


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db_session] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
