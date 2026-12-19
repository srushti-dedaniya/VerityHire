"""PostgreSQL database connection layer using SQLAlchemy 2.x.

All PostgreSQL-specific engine/session logic is isolated in this module.
"""

from collections.abc import Generator
import logging

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Declarative base class for all SQLAlchemy ORM models."""


_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_postgres_engine() -> Engine:
    """Lazily initialize and return the SQLAlchemy Engine for PostgreSQL."""
    global _engine, _SessionLocal
    if _engine is None:
        settings = get_settings()
        if not settings.database_url:
            raise RuntimeError(
                "DATABASE_URL is not configured. Set it in Backend/.env before connecting."
            )
        _engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_max_overflow,
            pool_timeout=settings.db_pool_timeout_seconds,
            pool_recycle=settings.db_pool_recycle_seconds,
            connect_args={"connect_timeout": settings.db_connect_timeout_seconds},
            future=True,
        )
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)
    return _engine


def get_db_session() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    get_postgres_engine()
    assert _SessionLocal is not None
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_postgres_connection() -> tuple[bool, str]:
    """Verify PostgreSQL connectivity using a non-destructive SELECT 1 query."""
    settings = get_settings()
    if not settings.database_url:
        return False, "DATABASE_URL is not set."
    try:
        engine = get_postgres_engine()
        with engine.connect() as conn:
            version = conn.execute(text("SELECT version()")).scalar_one()
        short_version = str(version).split(",")[0]
        return True, f"Connected ({short_version})"
    except Exception as exc:
        logger.warning("PostgreSQL connectivity check failed: %s", exc)
        return False, f"Connection failed: {type(exc).__name__}"
