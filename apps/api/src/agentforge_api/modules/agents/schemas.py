"""Pydantic API schemas for Agent Studio CRUD and dry-run previews."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from agentforge_api.modules.agents.permissions import DEFAULT_PERMISSION_SCOPES

AGENT_SLUG_PATTERN = r"^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$"
MAX_SYSTEM_PROMPT_CHARS = 4_000
MAX_TASK_PROMPT_CHARS = 4_000


class AgentCreateRequest(BaseModel):
    slug: str = Field(min_length=3, max_length=64, pattern=AGENT_SLUG_PATTERN)
    name: str = Field(min_length=2, max_length=120)
    role: str = Field(min_length=2, max_length=64)
    provider_slug: str = Field(default="demo", min_length=1, max_length=64)
    model_name: str | None = Field(default=None, min_length=1, max_length=128)
    system_prompt: str = Field(min_length=1, max_length=MAX_SYSTEM_PROMPT_CHARS)
    max_tokens: int = Field(default=512, ge=1, le=4096)
    max_steps: int = Field(default=5, ge=1, le=20)
    timeout_seconds: int = Field(default=30, ge=1, le=120)
    permissions: list[str] = Field(
        default_factory=lambda: list(DEFAULT_PERMISSION_SCOPES),
        max_length=12,
    )


class AgentUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    role: str | None = Field(default=None, min_length=2, max_length=64)
    provider_slug: str | None = Field(default=None, min_length=1, max_length=64)
    model_name: str | None = Field(default=None, min_length=1, max_length=128)
    system_prompt: str | None = Field(
        default=None, min_length=1, max_length=MAX_SYSTEM_PROMPT_CHARS
    )
    max_tokens: int | None = Field(default=None, ge=1, le=4096)
    max_steps: int | None = Field(default=None, ge=1, le=20)
    timeout_seconds: int | None = Field(default=None, ge=1, le=120)
    permissions: list[str] | None = Field(default=None, max_length=12)


class AgentResponse(BaseModel):
    id: str
    slug: str
    name: str
    role: str
    provider_slug: str
    model_name: str
    system_prompt: str
    max_tokens: int
    max_steps: int
    timeout_seconds: int
    permissions: list[str]
    version: int
    created_at: datetime
    updated_at: datetime


class AgentListResponse(BaseModel):
    agents: list[AgentResponse]
    allowed_permissions: list[str]
    blocked_permissions: list[str]
    correlation_id: str


class AgentDeleteResponse(BaseModel):
    slug: str
    deleted: bool
    audit_persisted: bool
    correlation_id: str


class AgentDryRunRequest(BaseModel):
    task_prompt: str = Field(min_length=1, max_length=MAX_TASK_PROMPT_CHARS)
    max_tokens: int | None = Field(default=None, ge=1, le=4096)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)


class AgentRunResponse(BaseModel):
    id: str
    agent_id: str
    provider_slug: str
    status: str
    is_demo: bool
    prompt_tokens: int | None
    completion_tokens: int | None
    latency_ms: int | None
    correlation_id: str
    result_summary_json: dict[str, Any] | None
    created_at: datetime


class AgentRunListResponse(BaseModel):
    agent_slug: str
    runs: list[AgentRunResponse]
    correlation_id: str


class AgentDryRunResponse(BaseModel):
    agent_slug: str
    provider_slug: str
    provider_type: str
    model: str
    status: str
    is_demo: bool
    content: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: int
    finish_reason: str
    effective_max_tokens: int
    run_persisted: bool
    audit_persisted: bool
    correlation_id: str
