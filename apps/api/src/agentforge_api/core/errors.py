"""Structured error contracts and centralized FastAPI exception handlers."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from agentforge_api.core.logging import correlation_id_var
from agentforge_api.core.redaction import redact_mapping, redact_text

logger = logging.getLogger("agentforge_api.errors")


class ErrorDetail(BaseModel):
    code: str
    message: str
    correlation_id: str
    details: dict[str, Any] | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


class AppError(Exception):
    """Domain-level exception rendered as a structured ErrorResponse."""

    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


def _build_error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    sanitized_details = redact_mapping(details) if details is not None else None
    payload = ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=redact_text(message),
            correlation_id=correlation_id_var.get(),
            details=sanitized_details,
        )
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump())


async def handle_unexpected_error(request: Request, _exc: Exception) -> JSONResponse:
    logger.exception(
        "Unhandled server exception",
        extra={"extra_fields": {"path": request.url.path, "method": request.method}},
    )
    return _build_error_response(
        status_code=500,
        code="internal_server_error",
        message="An unexpected internal error occurred.",
    )


async def handle_app_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, AppError):
        return await handle_unexpected_error(request, exc)
    return _build_error_response(
        status_code=exc.status_code,
        code=exc.code,
        message=exc.message,
        details=exc.details,
    )


async def handle_http_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, StarletteHTTPException):
        return await handle_unexpected_error(request, exc)
    message = exc.detail if isinstance(exc.detail, str) else "HTTP request error."
    return _build_error_response(
        status_code=exc.status_code,
        code="http_error",
        message=message,
    )


async def handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        return await handle_unexpected_error(request, exc)
    sanitized_issues = [
        {
            "loc": [str(part) for part in issue.get("loc", ())],
            "msg": redact_text(str(issue.get("msg", "Invalid value"))),
            "type": str(issue.get("type", "validation_error")),
        }
        for issue in exc.errors()
    ]
    return _build_error_response(
        status_code=422,
        code="validation_error",
        message="Request validation failed.",
        details={"issues": sanitized_issues},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach structured exception handlers to the FastAPI application."""
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(StarletteHTTPException, handle_http_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(Exception, handle_unexpected_error)
