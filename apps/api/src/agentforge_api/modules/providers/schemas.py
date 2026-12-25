"""Pydantic API schemas for Model Gateway providers and generation."""

from typing import Literal

from pydantic import BaseModel, Field

MAX_PROMPT_CHARS = 16_000
MAX_SYSTEM_PROMPT_CHARS = 4_000


class ProviderInfoResponse(BaseModel):
    slug: str
    display_name: str
    provider_type: str
    base_url: str | None
    default_model: str
    is_local: bool
    is_demo: bool
    egress_blocked: bool
    api_key_env_var: str | None
    key_configured: bool


class ProviderListResponse(BaseModel):
    cloud_egress_allowed: bool
    providers: list[ProviderInfoResponse]
    correlation_id: str


class ProviderTestResponse(BaseModel):
    provider_slug: str
    provider_type: str
    status: Literal["ok", "unreachable", "error"]
    is_local: bool
    is_demo: bool
    latency_ms: int
    message: str
    audit_persisted: bool
    correlation_id: str


class ModelDescriptorResponse(BaseModel):
    id: str
    owned_by: str | None = None


class ModelListResponse(BaseModel):
    provider_slug: str
    models: list[ModelDescriptorResponse]
    audit_persisted: bool
    correlation_id: str


class GenerateRequest(BaseModel):
    provider_slug: str = Field(default="demo", min_length=1, max_length=64)
    model: str | None = Field(default=None, min_length=1, max_length=128)
    prompt: str = Field(min_length=1, max_length=MAX_PROMPT_CHARS)
    system_prompt: str | None = Field(default=None, max_length=MAX_SYSTEM_PROMPT_CHARS)
    max_tokens: int = Field(default=512, ge=1, le=4096)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    timeout_seconds: float = Field(default=30.0, ge=1.0, le=120.0)
    fallback_providers: list[str] | None = Field(default=None, max_length=3)
    max_estimated_cost_usd: float | None = Field(default=None, gt=0.0, le=100.0)


class TokenUsageResponse(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class GenerateResponse(BaseModel):
    provider_slug: str
    provider_type: str
    model: str
    is_demo: bool
    content: str
    usage: TokenUsageResponse
    latency_ms: int
    finish_reason: str
    estimated_cost_usd: float = 0.0
    pricing_source: str = "local_zero_cost"
    routing_attempt: int = 1
    routed_from: str | None = None
    fallback_reason: str | None = None
    audit_persisted: bool
    correlation_id: str


class BudgetStatusResponse(BaseModel):
    date_utc: str
    tokens_used: int
    daily_token_limit: int
    tokens_remaining: int
    estimated_cost_usd: float
    daily_budget_usd: float
    budget_remaining_usd: float
    request_count: int
    persistent: bool
    source: Literal["mysql_audit_logs", "unavailable_db_unconfigured", "unavailable_db_error"]
    cloud_fallback_providers: list[str]
    pricing_note: str
    correlation_id: str
