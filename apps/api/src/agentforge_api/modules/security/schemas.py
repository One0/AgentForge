"""Pydantic contracts for the Security Center API."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

PostureStatus = Literal["pass", "warn", "fail", "info"]


class SecurityPostureCheck(BaseModel):
    id: str
    label: str
    status: PostureStatus
    value: str
    detail: str


class SecurityPostureSummary(BaseModel):
    pass_count: int
    warn_count: int
    fail_count: int
    info_count: int


class SecurityPolicyMatrix(BaseModel):
    agent_allowed_scopes: list[str]
    agent_blocked_scopes: list[str]
    workflow_allowed_actions: list[str]
    workflow_blocked_actions: list[str]
    allowed_api_key_env_vars: list[str]
    secret_guard_rules: list[str]


class SecurityConfigFlags(BaseModel):
    environment: str
    deployment_profile: str
    demo_mode: bool
    auth_required: bool
    cookie_secure: bool
    cookie_samesite: str
    cloud_egress_allowed: bool
    github_egress_allowed: bool
    outbound_secret_guard: bool
    daily_cloud_token_limit: int
    daily_cloud_budget_usd: float
    cloud_fallback_providers: list[str]
    github_repo: str
    github_token_configured: bool
    providers_configured: dict[str, bool]


class SecurityTelemetryCounts(BaseModel):
    active_sessions: int
    locked_accounts: int
    failed_logins_24h: int
    security_alerts_24h: int


class SecurityAlertEvent(BaseModel):
    event_type: str
    outcome: str
    resource_type: str
    correlation_id: str
    created_at: datetime


class SecurityTelemetry(BaseModel):
    available: bool
    source: str
    counts: SecurityTelemetryCounts | None
    recent_alerts: list[SecurityAlertEvent]
    note: str | None = None


class SecurityOverviewResponse(BaseModel):
    summary: SecurityPostureSummary
    checks: list[SecurityPostureCheck]
    config: SecurityConfigFlags
    policies: SecurityPolicyMatrix
    telemetry: SecurityTelemetry
    correlation_id: str


class SecretScanPreviewRequest(BaseModel):
    text: str = Field(max_length=16_000)


class SecretScanPreviewResponse(BaseModel):
    guard_enabled: bool
    blocked: bool
    matched_rules: list[str]
    rules_checked: int
    input_length: int
    persisted: bool
    correlation_id: str
