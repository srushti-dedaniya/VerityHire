"""Application exception definitions and FastAPI global exception handlers."""

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.core.logging import request_id_var

logger = logging.getLogger(__name__)


class VerityHireError(Exception):
    """Base domain exception for controlled API errors."""

    def __init__(self, message: str, status_code: int = status.HTTP_400_BAD_REQUEST) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _with_request_id(payload: dict[str, object]) -> dict[str, object]:
    rid = request_id_var.get()
    if rid and rid != "-":
        payload["request_id"] = rid
    return payload


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers that never leak stack traces or DB internals."""

    @app.exception_handler(VerityHireError)
    async def domain_error_handler(_request: Request, exc: VerityHireError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_with_request_id({"detail": exc.message}),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        clean_errors = [
            {"loc": err.get("loc", []), "msg": err.get("msg", "Invalid value"), "type": err.get("type", "value_error")}
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=_with_request_id({"detail": clean_errors}),
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_error_handler(_request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.error("Database error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=_with_request_id({"detail": "A database error occurred. Please try again."}),
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_with_request_id({"detail": "Internal server error"}),
        )
