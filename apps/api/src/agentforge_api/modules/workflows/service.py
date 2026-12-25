"""Application service orchestrating persistent workflows and approval gates."""

from datetime import UTC, datetime
from typing import cast
from uuid import uuid4

from agentforge_api.core.errors import AppError
from agentforge_api.core.logging import correlation_id_var
from agentforge_api.core.redaction import redact_text
from agentforge_api.modules.audit.models import AuditLogRecord, build_audit_log
from agentforge_api.modules.workflows.models import (
    ApprovalRecord,
    WorkflowRecord,
    WorkflowRunRecord,
)
from agentforge_api.modules.workflows.policy import (
    ALLOWED_ACTION_TYPES,
    BLOCKED_ACTION_TYPES,
    validate_dag,
)
from agentforge_api.modules.workflows.repository import WorkflowRepository
from agentforge_api.modules.workflows.schemas import (
    ApprovalDecisionRequest,
    ApprovalDecisionResponse,
    ApprovalListResponse,
    ApprovalResponse,
    ApprovalStatus,
    AuditEventSummary,
    RiskLevel,
    WorkflowCreateRequest,
    WorkflowDeleteResponse,
    WorkflowGraphSchema,
    WorkflowListResponse,
    WorkflowResponse,
    WorkflowRunCreateRequest,
    WorkflowRunDetailResponse,
    WorkflowRunListResponse,
    WorkflowRunResponse,
    WorkflowRunStatus,
)


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def _ensure_utc_opt(dt: datetime | None) -> datetime | None:
    return _ensure_utc(dt) if dt is not None else None


def _to_workflow_response(record: WorkflowRecord) -> WorkflowResponse:
    return WorkflowResponse(
        id=record.id,
        slug=record.slug,
        name=record.name,
        version=record.version,
        graph=WorkflowGraphSchema.model_validate(record.graph_json),
        created_at=_ensure_utc(record.created_at),
    )


def _to_approval_response(record: ApprovalRecord) -> ApprovalResponse:
    return ApprovalResponse(
        id=record.id,
        workflow_run_id=record.workflow_run_id,
        action_type=record.action_type,
        risk_level=cast(RiskLevel, record.risk_level),
        status=cast(ApprovalStatus, record.status),
        decided_by=record.decided_by,
        decision_note=record.decision_note,
        created_at=_ensure_utc(record.created_at),
        decided_at=_ensure_utc_opt(record.decided_at),
    )


def _to_audit_summary(record: AuditLogRecord) -> AuditEventSummary:
    return AuditEventSummary(
        id=record.id,
        event_type=record.event_type,
        actor_type=record.actor_type,
        actor_id=record.actor_id,
        resource_type=record.resource_type,
        resource_id=record.resource_id,
        outcome=record.outcome,
        correlation_id=record.correlation_id,
        details_json=record.details_json,
        created_at=_ensure_utc(record.created_at),
    )


def _to_run_response(
    record: WorkflowRunRecord,
    *,
    workflow_slug: str,
    latest_approval: ApprovalRecord | None,
    idempotent_replay: bool = False,
) -> WorkflowRunResponse:
    return WorkflowRunResponse(
        id=record.id,
        workflow_id=record.workflow_id,
        workflow_slug=workflow_slug,
        idempotency_key=record.idempotency_key,
        status=cast(WorkflowRunStatus, record.status),
        checkpoint_json=record.checkpoint_json,
        started_at=_ensure_utc(record.started_at),
        finished_at=_ensure_utc_opt(record.finished_at),
        latest_approval=(
            _to_approval_response(latest_approval) if latest_approval is not None else None
        ),
        idempotent_replay=idempotent_replay,
    )


def _validate_graph(graph: WorkflowGraphSchema) -> tuple[list[str], str]:
    return validate_dag(
        node_ids=[node.id for node in graph.nodes],
        node_types={node.id: node.node_type for node in graph.nodes},
        node_actions={node.id: node.action_type for node in graph.nodes},
        edges=[(edge.source, edge.target) for edge in graph.edges],
    )


class WorkflowService:
    """Domain service for workflows, idempotent runs, and Human Approval Gates."""

    def __init__(self, repo: WorkflowRepository) -> None:
        self._repo = repo

    def list_workflows(self) -> WorkflowListResponse:
        records = self._repo.list_workflows()
        return WorkflowListResponse(
            workflows=[_to_workflow_response(item) for item in records],
            allowed_action_types=sorted(ALLOWED_ACTION_TYPES),
            blocked_action_types=sorted(BLOCKED_ACTION_TYPES),
            correlation_id=correlation_id_var.get(),
        )

    def get_workflow(self, slug: str) -> WorkflowResponse:
        record = self._repo.get_workflow_by_slug(slug)
        if record is None:
            raise AppError(
                code="workflow_not_found",
                message=f"Workflow '{slug}' was not found.",
                status_code=404,
            )
        return _to_workflow_response(record)

    def create_workflow(self, payload: WorkflowCreateRequest) -> WorkflowResponse:
        _validate_graph(payload.graph)
        record = WorkflowRecord(
            slug=payload.slug,
            name=payload.name.strip(),
            version=1,
            graph_json=payload.graph.model_dump(),
        )
        created = self._repo.create_workflow(record)
        return _to_workflow_response(created)

    def delete_workflow(self, slug: str) -> WorkflowDeleteResponse:
        deleted = self._repo.delete_workflow(slug)
        if not deleted:
            raise AppError(
                code="workflow_not_found",
                message=f"Workflow '{slug}' was not found.",
                status_code=404,
            )
        return WorkflowDeleteResponse(
            deleted=True,
            slug=slug,
            correlation_id=correlation_id_var.get(),
        )

    def start_run(
        self,
        slug: str,
        payload: WorkflowRunCreateRequest,
    ) -> WorkflowRunDetailResponse:
        workflow = self._repo.get_workflow_by_slug(slug)
        if workflow is None:
            raise AppError(
                code="workflow_not_found",
                message=f"Workflow '{slug}' was not found.",
                status_code=404,
            )

        idempotency_key = payload.idempotency_key or f"wf-{uuid4().hex}"
        existing = self._repo.get_run_by_idempotency_key(idempotency_key)
        if existing is not None:
            if existing.workflow_id != workflow.id:
                raise AppError(
                    code="idempotency_key_conflict",
                    message=(
                        f"Idempotency key '{idempotency_key}' belongs to a different workflow."
                    ),
                    status_code=409,
                )
            return self._build_run_detail(existing, workflow_slug=slug, idempotent_replay=True)

        graph = WorkflowGraphSchema.model_validate(workflow.graph_json)
        topo_order, gate_node_id = _validate_graph(graph)
        gate_node = next(node for node in graph.nodes if node.id == gate_node_id)
        action_type = gate_node.action_type or "patch:draft_review"
        risk_level: RiskLevel = gate_node.risk_level or "low"
        correlation_id = correlation_id_var.get()

        node_statuses: dict[str, str] = {
            nid: ("awaiting_approval" if nid == gate_node_id else "completed") for nid in topo_order
        }
        checkpoint = {
            "execution_mode": "simulated_steps_live_gate",
            "is_demo_steps": True,
            "current_step_id": gate_node_id,
            "node_statuses": node_statuses,
            "correlation_id": correlation_id,
            "summary": (
                f"Simulated {len(topo_order) - 1} pre-gate step(s); "
                "paused at live Human Approval Gate."
            ),
        }

        run_record = WorkflowRunRecord(
            workflow_id=workflow.id,
            idempotency_key=idempotency_key,
            status="paused",
            checkpoint_json=checkpoint,
        )
        approval_record = ApprovalRecord(
            workflow_run_id="",
            action_type=action_type,
            risk_level=risk_level,
            status="pending",
        )
        audit_entry = build_audit_log(
            event_type="workflow.run_paused_for_approval",
            actor_type="system",
            actor_id="workflow-engine",
            resource_type="workflow_run",
            resource_id=None,
            outcome="pending",
            correlation_id=correlation_id,
            details={
                "workflow_slug": slug,
                "action_type": action_type,
                "risk_level": risk_level,
                "execution_mode": "simulated_steps_live_gate",
                "simulated_steps_count": len(topo_order) - 1,
            },
        )

        try:
            created_run, created_approval = self._repo.create_paused_run(
                run=run_record,
                approval=approval_record,
                audit_entry=audit_entry,
            )
        except AppError as exc:
            if exc.code != "idempotency_key_conflict":
                raise
            replay = self._repo.get_run_by_idempotency_key(idempotency_key)
            if replay is None or replay.workflow_id != workflow.id:
                raise
            return self._build_run_detail(replay, workflow_slug=slug, idempotent_replay=True)

        audit_events = self._repo.list_audit_events(
            correlation_ids=[correlation_id],
            resource_ids=[created_run.id, created_approval.id],
            limit=20,
        )
        return WorkflowRunDetailResponse(
            run=_to_run_response(
                created_run,
                workflow_slug=slug,
                latest_approval=created_approval,
                idempotent_replay=False,
            ),
            approvals=[_to_approval_response(created_approval)],
            audit_events=[_to_audit_summary(item) for item in audit_events],
            correlation_id=correlation_id,
        )

    def list_runs(self, slug: str, limit: int = 10) -> WorkflowRunListResponse:
        workflow = self._repo.get_workflow_by_slug(slug)
        if workflow is None:
            raise AppError(
                code="workflow_not_found",
                message=f"Workflow '{slug}' was not found.",
                status_code=404,
            )
        runs = self._repo.list_runs_for_workflow(workflow.id, limit=limit)
        items: list[WorkflowRunResponse] = []
        for run in runs:
            approvals = self._repo.list_approvals(workflow_run_id=run.id, limit=1)
            latest = approvals[0] if approvals else None
            items.append(_to_run_response(run, workflow_slug=slug, latest_approval=latest))
        return WorkflowRunListResponse(
            runs=items,
            correlation_id=correlation_id_var.get(),
        )

    def get_run_detail(self, run_id: str) -> WorkflowRunDetailResponse:
        run = self._repo.get_run_by_id(run_id)
        if run is None:
            raise AppError(
                code="workflow_run_not_found",
                message=f"Workflow run '{run_id}' was not found.",
                status_code=404,
            )
        workflow = self._repo.get_workflow_by_id(run.workflow_id)
        workflow_slug = workflow.slug if workflow is not None else "unknown"
        return self._build_run_detail(run, workflow_slug=workflow_slug, idempotent_replay=False)

    def cancel_run(self, run_id: str) -> WorkflowRunDetailResponse:
        run, approvals, workflow_slug = self._repo.cancel_run(
            run_id=run_id,
            correlation_id=correlation_id_var.get(),
        )
        return self._build_run_detail_from_records(
            run=run,
            approvals=approvals,
            workflow_slug=workflow_slug,
            idempotent_replay=False,
        )

    def list_approvals(
        self,
        *,
        status: ApprovalStatus | None = None,
        limit: int = 25,
    ) -> ApprovalListResponse:
        records = self._repo.list_approvals(status=status, limit=limit)
        return ApprovalListResponse(
            approvals=[_to_approval_response(item) for item in records],
            correlation_id=correlation_id_var.get(),
        )

    def decide_approval(
        self,
        approval_id: str,
        payload: ApprovalDecisionRequest,
    ) -> ApprovalDecisionResponse:
        decided_by = payload.decided_by.strip() or "owner"
        sanitized_note: str | None = None
        if payload.note is not None and payload.note.strip():
            sanitized_note = redact_text(payload.note.strip())[:500]
        correlation_id = correlation_id_var.get()

        approval, run, workflow_slug = self._repo.decide_approval(
            approval_id=approval_id,
            decision=payload.decision,
            decided_by=decided_by,
            sanitized_note=sanitized_note,
            correlation_id=correlation_id,
        )
        return ApprovalDecisionResponse(
            approval=_to_approval_response(approval),
            run=_to_run_response(run, workflow_slug=workflow_slug, latest_approval=approval),
            audit_persisted=True,
            correlation_id=correlation_id,
        )

    def _build_run_detail(
        self,
        run: WorkflowRunRecord,
        *,
        workflow_slug: str,
        idempotent_replay: bool,
    ) -> WorkflowRunDetailResponse:
        approvals = self._repo.list_approvals(workflow_run_id=run.id, limit=10)
        return self._build_run_detail_from_records(
            run=run,
            approvals=approvals,
            workflow_slug=workflow_slug,
            idempotent_replay=idempotent_replay,
        )

    def _build_run_detail_from_records(
        self,
        *,
        run: WorkflowRunRecord,
        approvals: list[ApprovalRecord],
        workflow_slug: str,
        idempotent_replay: bool,
    ) -> WorkflowRunDetailResponse:
        corr_ids = [
            value for value in (str(run.checkpoint_json.get("correlation_id") or ""),) if value
        ]
        res_ids = [run.id, *(item.id for item in approvals)]
        audit_events = self._repo.list_audit_events(
            correlation_ids=corr_ids,
            resource_ids=res_ids,
            limit=20,
        )
        latest = approvals[0] if approvals else None
        return WorkflowRunDetailResponse(
            run=_to_run_response(
                run,
                workflow_slug=workflow_slug,
                latest_approval=latest,
                idempotent_replay=idempotent_replay,
            ),
            approvals=[_to_approval_response(item) for item in approvals],
            audit_events=[_to_audit_summary(item) for item in audit_events],
            correlation_id=correlation_id_var.get(),
        )
