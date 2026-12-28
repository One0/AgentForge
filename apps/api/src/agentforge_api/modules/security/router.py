"""FastAPI routes for the read-only Security Center and in-memory secret guard preview."""

from typing import Annotated

from fastapi import APIRouter, Depends

from agentforge_api.core.config import Settings, get_settings
from agentforge_api.modules.security.schemas import (
    SecretScanPreviewRequest,
    SecretScanPreviewResponse,
    SecurityOverviewResponse,
)
from agentforge_api.modules.security.service import SecurityCenterService

security_router = APIRouter(prefix="/security", tags=["security"])


def get_security_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> SecurityCenterService:
    """Construct a SecurityCenterService bound to runtime settings."""
    return SecurityCenterService(settings)


@security_router.get("/overview", response_model=SecurityOverviewResponse)
def get_security_overview(
    service: Annotated[SecurityCenterService, Depends(get_security_service)],
) -> SecurityOverviewResponse:
    """Return non-secret security posture checks, policy matrices, and aggregate telemetry."""
    return service.get_overview()


@security_router.post("/scan-preview", response_model=SecretScanPreviewResponse)
def preview_outbound_secret_scan(
    payload: SecretScanPreviewRequest,
    service: Annotated[SecurityCenterService, Depends(get_security_service)],
) -> SecretScanPreviewResponse:
    """Evaluate outbound secret guard rules in memory and return matched rule names only."""
    return service.scan_preview(payload.text)
