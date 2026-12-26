"""Pydantic API schemas for Agent Teams CRUD and orchestration runs."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from agentforge_api.modules.teams.policy import (
    MAX_TEAM_MEMBERS,
    OrchestrationMode,
    TeamRole,
    TurnStage,
)

TEAM_SLUG_PATTERN = r"^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$"
MAX_DESCRIPTION_CHARS = 1_000
MAX_TASK_PROMPT_CHARS = 4_000


class TeamMemberInput(BaseModel):
    agent_slug: str = Field(min_length=3, max_length=64)
    team_role: TeamRole
    step_order: int = Field(ge=1, le=20)
    is_required: bool = True


class TeamCreateRequest(BaseModel):
    slug: str = Field(min_length=3, max_length=64, pattern=TEAM_SLUG_PATTERN)
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=MAX_DESCRIPTION_CHARS)
    orchestration_mode: OrchestrationMode = "sequential"
    max_turns: int = Field(default=6, ge=1, le=12)
    max_tokens_per_turn: int = Field(default=512, ge=1, le=4096)
    timeout_seconds: int = Field(default=30, ge=1, le=120)
    members: list[TeamMemberInput] = Field(min_length=1, max_length=MAX_TEAM_MEMBERS)


class TeamUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=MAX_DESCRIPTION_CHARS)
    orchestration_mode: OrchestrationMode | None = None
    max_turns: int | None = Field(default=None, ge=1, le=12)
    max_tokens_per_turn: int | None = Field(default=None, ge=1, le=4096)
    timeout_seconds: int | None = Field(default=None, ge=1, le=120)
    members: list[TeamMemberInput] | None = Field(
        default=None,
        min_length=1,
        max_length=MAX_TEAM_MEMBERS,
    )


class TeamMemberResponse(BaseModel):
    id: str
    agent_id: str
    agent_slug: str
    agent_name: str
    agent_role: str
    provider_slug: str
    model_name: str
    team_role: TeamRole
    step_order: int
    is_required: bool


class TeamResponse(BaseModel):
    id: str
    slug: str
    name: str
    description: str | None
    orchestration_mode: OrchestrationMode
    max_turns: int
    max_tokens_per_turn: int
    timeout_seconds: int
    version: int
    members: list[TeamMemberResponse]
    created_at: datetime
    updated_at: datetime


class TeamListResponse(BaseModel):
    teams: list[TeamResponse]
    allowed_modes: list[OrchestrationMode]
    allowed_roles: list[TeamRole]
    max_members: int
    correlation_id: str


class TeamDeleteResponse(BaseModel):
    slug: str
    deleted: bool
    audit_persisted: bool
    correlation_id: str


class TeamRunRequest(BaseModel):
    task_prompt: str = Field(min_length=1, max_length=MAX_TASK_PROMPT_CHARS)
    max_tokens_per_turn: int | None = Field(default=None, ge=1, le=4096)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)


class TeamTurnResponse(BaseModel):
    turn_index: int
    stage: TurnStage
    agent_slug: str
    team_role: TeamRole
    provider_slug: str
    provider_type: str
    model: str
    is_demo: bool
    content: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: int
    finish_reason: str
    effective_max_tokens: int


class TeamRunRecordResponse(BaseModel):
    id: str
    team_id: str
    orchestration_mode: OrchestrationMode
    status: str
    is_demo: bool
    total_prompt_tokens: int
    total_completion_tokens: int
    total_tokens: int
    total_latency_ms: int
    turns_executed: int
    correlation_id: str
    transcript_summary_json: dict[str, Any] | None
    created_at: datetime


class TeamRunListResponse(BaseModel):
    team_slug: str
    runs: list[TeamRunRecordResponse]
    correlation_id: str


class TeamRunResponse(BaseModel):
    team_slug: str
    orchestration_mode: OrchestrationMode
    status: str
    is_demo: bool
    turns_executed: int
    total_prompt_tokens: int
    total_completion_tokens: int
    total_tokens: int
    total_latency_ms: int
    turns: list[TeamTurnResponse]
    run_persisted: bool
    audit_persisted: bool
    correlation_id: str
