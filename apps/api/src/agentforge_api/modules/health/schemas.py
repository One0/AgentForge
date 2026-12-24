"""Response schemas for health, readiness, and system status endpoints."""

from typing import Literal

from pydantic import BaseModel

from agentforge_api.core.config import Environment

CheckState = Literal["ok", "error", "not_configured", "not_checked"]
ReadinessStatus = Literal["ok", "degraded"]


class SubsystemChecks(BaseModel):
    api: CheckState
    database: CheckState
    lm_studio: CheckState


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str
    version: str
    environment: Environment
    demo_mode: bool
    cloud_egress_allowed: bool
    checks: SubsystemChecks
    correlation_id: str


class ReadinessResponse(BaseModel):
    status: ReadinessStatus
    ready: bool
    service: str
    version: str
    environment: Environment
    demo_mode: bool
    checks: SubsystemChecks
    correlation_id: str


class ProviderFlags(BaseModel):
    lm_studio: bool
    openai: bool
    anthropic: bool
    gemini: bool


class SystemStatusResponse(BaseModel):
    service: str
    version: str
    environment: Environment
    demo_mode: bool
    cloud_egress_allowed: bool
    lm_studio_default_model: str
    providers_configured: ProviderFlags
    database_password_configured: bool
    correlation_id: str
