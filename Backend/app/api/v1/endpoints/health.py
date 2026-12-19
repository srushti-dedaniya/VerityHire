"""Health-check endpoint for verifying API and database connectivity."""

from fastapi import APIRouter

from app.core.config import get_settings
from app.database.database_factory import check_database_health

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Check API and database health")
def health_check() -> dict[str, object]:
    """Return service status, version, environment, and database health."""
    settings = get_settings()
    db_status = check_database_health()
    overall_status = "ok" if db_status["connected"] else "degraded"
    return {
        "status": overall_status,
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "database": db_status,
    }
