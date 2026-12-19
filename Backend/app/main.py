"""VerityHire FastAPI application entry point with production security middleware."""

from contextlib import asynccontextmanager
import logging
import time
import uuid

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.v1.endpoints.health import (
    health_check as api_health_check,
    liveness_check,
    readiness_check,
)
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, request_id_var
from app.database.database_factory import check_database_health

logger = logging.getLogger(__name__)


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Assigns a traceable X-Request-ID and emits structured request duration logs."""

    async def dispatch(self, request: Request, call_next) -> Response:
        incoming_id = request.headers.get("x-request-id", "").strip()
        rid = incoming_id[:64] if incoming_id else uuid.uuid4().hex
        token = request_id_var.set(rid)
        started = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            request_id_var.reset(token)
        response.headers["X-Request-ID"] = rid
        if request.url.path not in ("/health/live", "/api/v1/health/live"):
            logger.info(
                "%s %s -> %s (%.2f ms)",
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
            )
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adds production HTTP security headers compatible with Monaco, WebRTC, and SPA."""

    async def dispatch(self, request: Request, call_next) -> Response:
        settings = get_settings()
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(self), microphone=(self), geolocation=(), payment=()"
        # Careful CSP for API responses (frontend SPA CSP is enforced via Nginx config)
        if not request.url.path.startswith(("/docs", "/redoc")):
            response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        if settings.enable_hsts or settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


class RequestBodySizeMiddleware(BaseHTTPMiddleware):
    """Reject excessively large HTTP bodies early based on Content-Length."""

    async def dispatch(self, request: Request, call_next) -> Response:
        settings = get_settings()
        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit():
            max_bytes = settings.max_request_body_mb * 1024 * 1024
            if int(content_length) > max_bytes:
                return JSONResponse(
                    status_code=413,
                    content={"detail": f"Request body exceeds limit of {settings.max_request_body_mb} MB."},
                )
        return await call_next(request)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Run startup diagnostics and reject insecure production defaults."""
    settings = get_settings()
    configure_logging(debug=settings.debug and not settings.is_production, json_format=settings.log_json or settings.is_production)
    prod_issues = settings.validate_production_settings()
    if prod_issues:
        joined = "; ".join(prod_issues)
        logger.critical("Production configuration check failed: %s", joined)
        raise RuntimeError(f"Insecure production configuration: {joined}")
    db_status = check_database_health()
    logger.info(
        "Starting %s v%s | env=%s | db=%s (connected=%s) | rate_limit=%s",
        settings.app_name,
        settings.app_version,
        settings.environment,
        db_status["type"],
        db_status["connected"],
        settings.provider_status()["rate_limit_backend"],
    )
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_application() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Shared backend and AI intelligence engine for the VerityHire "
            "Student Portal and HR Portal."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(RequestBodySizeMiddleware)
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(RequestContextMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "Accept"],
        expose_headers=["X-Request-ID"],
    )

    register_exception_handlers(application)
    application.include_router(api_router, prefix="/api/v1")

    # Root-level operational probes (Kubernetes / Docker / Reverse Proxy)
    application.add_api_route("/health", api_health_check, methods=["GET"], tags=["Health"], include_in_schema=False)
    application.add_api_route("/health/live", liveness_check, methods=["GET"], tags=["Health"], include_in_schema=False)
    application.add_api_route("/health/ready", readiness_check, methods=["GET"], tags=["Health"], include_in_schema=False)

    @application.get("/", tags=["Root"], include_in_schema=False)
    def root() -> dict[str, str]:
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "health": "/api/v1/health",
            "live": "/health/live",
            "ready": "/health/ready",
            "docs": "/docs",
        }

    return application


app = create_application()
