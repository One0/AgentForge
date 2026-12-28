"""FastAPI application factory for the AgentForge modular monolith."""

import logging
import re
import time
from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import Response

from agentforge_api import __version__
from agentforge_api.core.config import Settings, get_settings
from agentforge_api.core.errors import register_exception_handlers
from agentforge_api.core.logging import configure_logging, correlation_id_var
from agentforge_api.modules.agents.router import agents_router
from agentforge_api.modules.audit.router import audit_router
from agentforge_api.modules.auth.router import auth_router, enforce_api_access
from agentforge_api.modules.github.router import github_router
from agentforge_api.modules.health.router import health_router, system_router
from agentforge_api.modules.providers.router import models_router, providers_router
from agentforge_api.modules.security.router import security_router
from agentforge_api.modules.teams.router import teams_router
from agentforge_api.modules.workflows.router import workflows_router

_CORRELATION_ID_PATTERN = re.compile(r"^[A-Za-z0-9._\-]{1,64}$")
logger = logging.getLogger("agentforge_api.http")


def _resolve_correlation_id(raw_value: str | None) -> str:
    if raw_value is not None and _CORRELATION_ID_PATTERN.fullmatch(raw_value):
        return raw_value
    return uuid4().hex


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure a FastAPI instance."""
    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.agentforge_log_level)

    is_production = resolved_settings.agentforge_env == "production"
    app = FastAPI(
        title="AgentForge API",
        version=__version__,
        docs_url=None if is_production else "/docs",
        redoc_url=None if is_production else "/redoc",
        openapi_url=None if is_production else "/openapi.json",
    )

    if settings is not None:
        app.dependency_overrides[get_settings] = lambda: resolved_settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-Correlation-ID"],
    )

    @app.middleware("http")
    async def request_context_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        correlation_id = _resolve_correlation_id(request.headers.get("X-Correlation-ID"))
        token = correlation_id_var.set(correlation_id)
        started_at = time.perf_counter()
        try:
            response = await call_next(request)
            duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
            response.headers["X-Correlation-ID"] = correlation_id
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["Cache-Control"] = "no-store"
            logger.info(
                "HTTP request completed",
                extra={
                    "extra_fields": {
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": response.status_code,
                        "duration_ms": duration_ms,
                    }
                },
            )
            return response
        finally:
            correlation_id_var.reset(token)

    register_exception_handlers(app)
    app.include_router(health_router)
    api_deps = [Depends(enforce_api_access)]
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(system_router, prefix="/api/v1", dependencies=api_deps)
    app.include_router(agents_router, prefix="/api/v1", dependencies=api_deps)
    app.include_router(audit_router, prefix="/api/v1", dependencies=api_deps)
    app.include_router(providers_router, prefix="/api/v1", dependencies=api_deps)
    app.include_router(models_router, prefix="/api/v1", dependencies=api_deps)
    app.include_router(github_router, prefix="/api/v1", dependencies=api_deps)
    app.include_router(security_router, prefix="/api/v1", dependencies=api_deps)
    app.include_router(teams_router, prefix="/api/v1", dependencies=api_deps)
    app.include_router(workflows_router, prefix="/api/v1", dependencies=api_deps)
    return app


app = create_app()
