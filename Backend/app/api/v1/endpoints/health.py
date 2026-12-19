"""Health, liveness, and readiness probes without exposing secrets."""

from fastapi import APIRouter, Response, status

from app.core.cache import public_cache
from app.core.config import get_settings
from app.database.database_factory import check_database_health

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Check API, database, optional Redis, and provider configuration")
def health_check() -> dict[str, object]:
    """Return service status, version, environment, database health, and non-secret provider flags."""
    settings = get_settings()
    db_status = check_database_health()
    redis_status = public_cache.check_health()
    overall_status = "ok" if db_status["connected"] else "degraded"
    return {
        "status": overall_status,
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "database": db_status,
        "redis": redis_status,
        "providers": settings.provider_status(),
    }


@router.get("/health/live", summary="Liveness probe (process alive)")
def liveness_check() -> dict[str, str]:
    """Return 200 immediately if the API process is running."""
    return {"status": "alive"}


@router.get("/health/ready", summary="Readiness probe (database connectivity)")
def readiness_check(response: Response) -> dict[str, object]:
    """Return 200 when core DB dependency is ready; 503 otherwise.

    Non-essential external providers (Judge0, Redis, GitHub OAuth, AI keys) do
    NOT mark the whole application unready.
    """
    db_status = check_database_health()
    redis_status = public_cache.check_health()
    if not db_status["connected"]:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "not_ready", "database": db_status, "redis": redis_status}
    return {"status": "ready", "database": db_status, "redis": redis_status}
