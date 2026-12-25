"""Pydantic contracts for Workflows and Persistent Approval Gates."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

WorkflowNodeType = Literal["agent_step", "approval_gate"]
RiskLevel = Literal["low", "medium", "high", "critical"]
WorkflowRunStatus = Literal["pending", "running", "paused", "succeeded", "failed", "cancelled"]
ApprovalStatus = Literal["pending", "approved", "rejected", "expired"]
ApprovalDecision = Literal["approved", "rejected"]

SLUG_PATTERN = r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$"
NODE_ID_PATTERN = r"^[a-z0-9][a-z0-9_-]{0,47}$"
IDEMPOTENCY_PATTERN = r"^[A-Za-z0-9._:-]{1,128}$"


class WorkflowNodeSchema(BaseModel):
    id: str = Field(pattern=NODE_ID_PATTERN)
    title: str = Field(min_length=1, max_length=80)
    role: str = Field(min_length=1, max_length=80)
    summary: str = Field(min_length=1, max_length=300)
    node_type: WorkflowNodeType = "agent_step"
    action_type: str | None = Field(default=None, min_length=1, max_length=64)
    risk_level: RiskLevel | None = None
    simulated_model: str = Field(default="demo/deterministic-v1", min_length=1, max_length=128)
    guardrails: list[str] = Field(default_factory=list, max_length=8)
    artifact_preview: str = Field(default="", max_length=2000)


class WorkflowEdgeSchema(BaseModel):
    source: str = Field(pattern=NODE_ID_PATTERN)
    target: str = Field(pattern=NODE_ID_PATTERN)


class WorkflowGraphSchema(BaseModel):
    nodes: list[WorkflowNodeSchema] = Field(min_length=2, max_length=20)
    edges: list[WorkflowEdgeSchema] = Field(default_factory=list, max_length=40)


class WorkflowCreateRequest(BaseModel):
    slug: str = Field(pattern=SLUG_PATTERN)
    name: str = Field(min_length=1, max_length=120)
    graph: WorkflowGraphSchema


class WorkflowResponse(BaseModel):
    id: str
    slug: str
    name: str
    version: int
    graph: WorkflowGraphSchema
    created_at: datetime


class WorkflowListResponse(BaseModel):
    workflows: list[WorkflowResponse]
    allowed_action_types: list[str]
    blocked_action_types: list[str]
    correlation_id: str


class WorkflowDeleteResponse(BaseModel):
    deleted: bool
    slug: str
    correlation_id: str


class WorkflowRunCreateRequest(BaseModel):
    idempotency_key: str | None = Field(default=None, pattern=IDEMPOTENCY_PATTERN)


class ApprovalResponse(BaseModel):
    id: str
    workflow_run_id: str
    action_type: str
    risk_level: RiskLevel
    status: ApprovalStatus
    decided_by: str | None
    decision_note: str | None
    created_at: datetime
    decided_at: datetime | None


class AuditEventSummary(BaseModel):
    id: str
    event_type: str
    actor_type: str
    actor_id: str
    resource_type: str
    resource_id: str | None
    outcome: str
    correlation_id: str
    details_json: dict[str, Any] | None
    created_at: datetime


class WorkflowRunResponse(BaseModel):
    id: str
    workflow_id: str
    workflow_slug: str
    idempotency_key: str
    status: WorkflowRunStatus
    checkpoint_json: dict[str, Any]
    started_at: datetime
    finished_at: datetime | None
    latest_approval: ApprovalResponse | None
    idempotent_replay: bool = False


class WorkflowRunDetailResponse(BaseModel):
    run: WorkflowRunResponse
    approvals: list[ApprovalResponse]
    audit_events: list[AuditEventSummary]
    correlation_id: str


class WorkflowRunListResponse(BaseModel):
    runs: list[WorkflowRunResponse]
    correlation_id: str


class ApprovalDecisionRequest(BaseModel):
    decision: ApprovalDecision
    decided_by: str = Field(default="owner", min_length=1, max_length=128)
    note: str | None = Field(default=None, max_length=500)


class ApprovalDecisionResponse(BaseModel):
    approval: ApprovalResponse
    run: WorkflowRunResponse
    audit_persisted: bool
    correlation_id: str


class ApprovalListResponse(BaseModel):
    approvals: list[ApprovalResponse]
    correlation_id: str
