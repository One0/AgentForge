"""Routes exposing liveness health and non-secret runtime metadata."""

from typing import Annotated

from fastapi import APIRouter, Depends

from agentforge_api import __version__
from agentforge_api.core.config import Settings, get_settings
from agentforge_api.core.logging import correlation_id_var
from agentforge_api.modules.health.schemas import (
    HealthResponse,
    ProviderFlags,
    SubsystemChecks,
    SystemStatusResponse,
)

SERVICE_NAME = "agentforge-api"

health_router = APIRouter(tags=["health"])
system_router = APIRouter(prefix="/system", tags=["system"])


@health_router.get("/health", response_model=HealthResponse)
async def get_health(
    settings: Annotated[Settings, Depends(get_settings)],
) -> HealthResponse:
    """Return honest liveness status without leaking credentials."""
    return HealthResponse(
        status="ok",
        service=SERVICE_NAME,
        version=__version__,
        environment=settings.agentforge_env,
        demo_mode=settings.agentforge_demo_mode,
        cloud_egress_allowed=settings.agentforge_allow_cloud_egress,
        checks=SubsystemChecks(
            api="ok",
            database="not_checked",
            lm_studio="not_checked",
        ),
        correlation_id=correlation_id_var.get(),
    )


@system_router.get("/status", response_model=SystemStatusResponse)
async def get_system_status(
    settings: Annotated[Settings, Depends(get_settings)],
) -> SystemStatusResponse:
    """Return non-secret runtime flags and provider configuration status."""
    summary = settings.safe_summary()
    providers = summary["providers_configured"]
    assert_providers = providers if isinstance(providers, dict) else {}
    return SystemStatusResponse(
        service=SERVICE_NAME,
        version=__version__,
        environment=settings.agentforge_env,
        demo_mode=settings.agentforge_demo_mode,
        cloud_egress_allowed=settings.agentforge_allow_cloud_egress,
        lm_studio_default_model=settings.lm_studio_default_model,
        providers_configured=ProviderFlags(
            lm_studio=bool(assert_providers.get("lm_studio", False)),
            openai=bool(assert_providers.get("openai", False)),
            anthropic=bool(assert_providers.get("anthropic", False)),
            gemini=bool(assert_providers.get("gemini", False)),
        ),
        database_password_configured=bool(summary.get("database_password_configured", False)),
        correlation_id=correlation_id_var.get(),
    )
