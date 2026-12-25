"""Unit tests for workflows DAG policy, state machine, redaction, and API routes."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Table

from agentforge_api.core.errors import AppError
from agentforge_api.main import create_app
from agentforge_api.modules.audit.models import AuditLogRecord, build_audit_log
from agentforge_api.modules.workflows.models import (
    ApprovalRecord,
    WorkflowRecord,
    WorkflowRunRecord,
)
from agentforge_api.modules.workflows.router import get_workflow_service
from agentforge_api.modules.workflows.service import WorkflowService


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _sample_graph(action_type: str = "patch:draft_review") -> dict[str, Any]:
    return {
        "nodes": [
            {
                "id": "planner",
                "title": "Planner",
                "role": "Scope",
                "summary": "Break down scoped tasks.",
                "node_type": "agent_step",
            },
            {
                "id": "approval_gate",
                "title": "Approval Gate",
                "role": "Human Decision",
                "summary": "Pause for owner sign-off.",
                "node_type": "approval_gate",
                "action_type": action_type,
                "risk_level": "low",
            },
        ],
        "edges": [{"source": "planner", "target": "approval_gate"}],
    }


class InMemoryWorkflowRepo:
    """Thread-single in-memory fake implementing WorkflowRepository."""

    def __init__(self) -> None:
        self.workflows: dict[str, WorkflowRecord] = {}
        self.runs: dict[str, WorkflowRunRecord] = {}
        self.approvals: dict[str, ApprovalRecord] = {}
        self.audits: list[AuditLogRecord] = []

    def list_workflows(self) -> list[WorkflowRecord]:
        return sorted(self.workflows.values(), key=lambda w: w.created_at, reverse=True)

    def get_workflow_by_slug(self, slug: str) -> WorkflowRecord | None:
        for item in self.workflows.values():
            if item.slug == slug:
                return item
        return None

    def get_workflow_by_id(self, workflow_id: str) -> WorkflowRecord | None:
        return self.workflows.get(workflow_id)

    def create_workflow(self, record: WorkflowRecord) -> WorkflowRecord:
        if self.get_workflow_by_slug(record.slug) is not None:
            raise AppError(
                code="workflow_slug_conflict",
                message=f"Workflow slug '{record.slug}' already exists.",
                status_code=409,
            )
        record.id = record.id or str(uuid4())
        record.created_at = _utc_now()
        self.workflows[record.id] = record
        return record

    def delete_workflow(self, slug: str) -> bool:
        target = self.get_workflow_by_slug(slug)
        if target is None:
            return False
        del self.workflows[target.id]
        run_ids = [rid for rid, r in self.runs.items() if r.workflow_id == target.id]
        for rid in run_ids:
            del self.runs[rid]
            for aid in [k for k, a in self.approvals.items() if a.workflow_run_id == rid]:
                del self.approvals[aid]
        return True

    def get_run_by_idempotency_key(self, idempotency_key: str) -> WorkflowRunRecord | None:
        for run in self.runs.values():
            if run.idempotency_key == idempotency_key:
                return run
        return None

    def get_run_by_id(self, run_id: str) -> WorkflowRunRecord | None:
        return self.runs.get(run_id)

    def list_runs_for_workflow(
        self,
        workflow_id: str,
        limit: int = 10,
    ) -> list[WorkflowRunRecord]:
        matched = [r for r in self.runs.values() if r.workflow_id == workflow_id]
        matched.sort(key=lambda r: r.started_at, reverse=True)
        return matched[:limit]

    def create_paused_run(
        self,
        *,
        run: WorkflowRunRecord,
        approval: ApprovalRecord,
        audit_entry: AuditLogRecord,
    ) -> tuple[WorkflowRunRecord, ApprovalRecord]:
        if self.get_run_by_idempotency_key(run.idempotency_key) is not None:
            raise AppError(
                code="idempotency_key_conflict",
                message="Duplicate idempotency key.",
                status_code=409,
            )
        run.id = run.id or str(uuid4())
        run.started_at = _utc_now()
        self.runs[run.id] = run

        approval.id = approval.id or str(uuid4())
        approval.workflow_run_id = run.id
        approval.created_at = _utc_now()
        self.approvals[approval.id] = approval

        audit_entry.id = audit_entry.id or str(uuid4())
        audit_entry.resource_id = run.id
        audit_entry.created_at = _utc_now()
        self.audits.append(audit_entry)
        return run, approval

    def list_approvals(
        self,
        *,
        status: str | None = None,
        workflow_run_id: str | None = None,
        limit: int = 25,
    ) -> list[ApprovalRecord]:
        items = list(self.approvals.values())
        if status is not None:
            items = [a for a in items if a.status == status]
        if workflow_run_id is not None:
            items = [a for a in items if a.workflow_run_id == workflow_run_id]
        items.sort(key=lambda a: a.created_at, reverse=True)
        return items[:limit]

    def decide_approval(
        self,
        *,
        approval_id: str,
        decision: str,
        decided_by: str,
        sanitized_note: str | None,
        correlation_id: str,
    ) -> tuple[ApprovalRecord, WorkflowRunRecord, str]:
        approval = self.approvals.get(approval_id)
        if approval is None:
            raise AppError(code="approval_not_found", message="Not found.", status_code=404)
        run = self.runs.get(approval.workflow_run_id)
        if run is None:
            raise AppError(code="workflow_run_not_found", message="Not found.", status_code=404)
        if approval.status != "pending":
            raise AppError(
                code="approval_already_decided",
                message="Already decided.",
                status_code=409,
            )
        if run.status != "paused":
            raise AppError(code="workflow_run_not_paused", message="Not paused.", status_code=409)

        now = _utc_now()
        approval.status = decision
        approval.decided_by = decided_by
        approval.decision_note = sanitized_note
        approval.decided_at = now

        checkpoint = dict(run.checkpoint_json)
        statuses = dict(checkpoint.get("node_statuses") or {})
        gate_id = str(checkpoint.get("current_step_id") or "approval_gate")
        statuses[gate_id] = "completed" if decision == "approved" else "rejected"
        checkpoint["node_statuses"] = statuses
        checkpoint["decision"] = decision
        run.status = "succeeded" if decision == "approved" else "cancelled"
        run.checkpoint_json = checkpoint
        run.finished_at = now

        wf = self.workflows.get(run.workflow_id)
        slug = wf.slug if wf is not None else "unknown"
        audit = build_audit_log(
            event_type=f"workflow.approval_{decision}",
            actor_type="human",
            actor_id=decided_by,
            resource_type="approval",
            resource_id=approval.id,
            outcome=decision,
            correlation_id=correlation_id,
            details={
                "workflow_run_id": run.id,
                "workflow_slug": slug,
                "has_note": sanitized_note is not None,
                "note_length": len(sanitized_note) if sanitized_note is not None else 0,
            },
        )
        audit.id = str(uuid4())
        audit.created_at = now
        self.audits.append(audit)
        return approval, run, slug

    def cancel_run(
        self,
        *,
        run_id: str,
        correlation_id: str,
    ) -> tuple[WorkflowRunRecord, list[ApprovalRecord], str]:
        run = self.runs.get(run_id)
        if run is None:
            raise AppError(code="workflow_run_not_found", message="Not found.", status_code=404)
        if run.status in {"succeeded", "failed", "cancelled"}:
            raise AppError(code="workflow_run_terminal", message="Terminal.", status_code=409)
        now = _utc_now()
        approvals = self.list_approvals(workflow_run_id=run_id, limit=10)
        for approval in approvals:
            if approval.status == "pending":
                approval.status = "expired"
                approval.decided_at = now
        run.status = "cancelled"
        run.finished_at = now
        wf = self.workflows.get(run.workflow_id)
        slug = wf.slug if wf is not None else "unknown"
        audit = build_audit_log(
            event_type="workflow.run_cancelled",
            actor_type="human",
            actor_id="owner",
            resource_type="workflow_run",
            resource_id=run.id,
            outcome="cancelled",
            correlation_id=correlation_id,
            details={"workflow_slug": slug},
        )
        audit.id = str(uuid4())
        audit.created_at = now
        self.audits.append(audit)
        return run, approvals, slug

    def list_audit_events(
        self,
        *,
        correlation_ids: list[str],
        resource_ids: list[str],
        limit: int = 20,
    ) -> list[AuditLogRecord]:
        matched = [
            a
            for a in self.audits
            if a.correlation_id in correlation_ids or a.resource_id in resource_ids
        ]
        matched.sort(key=lambda a: a.created_at, reverse=True)
        return matched[:limit]


def _make_client() -> tuple[TestClient, InMemoryWorkflowRepo]:
    repo = InMemoryWorkflowRepo()
    app = create_app()
    app.dependency_overrides[get_workflow_service] = lambda: WorkflowService(repo)
    return TestClient(app), repo


def test_workflow_foreign_keys_resolve_in_metadata() -> None:
    resolved = 0
    for table in (WorkflowRunRecord.__table__, ApprovalRecord.__table__):
        assert isinstance(table, Table)
        for fk in table.foreign_keys:
            assert fk.column.table.name in {"workflows", "workflow_runs"}
            resolved += 1
    assert resolved == 2


@pytest.mark.parametrize(
    "bad_action",
    ["shell:exec", "git:push", "git:merge", "fs:delete", "cloud:egress_override", "unknown:op"],
)
def test_create_workflow_rejects_disallowed_action_types(bad_action: str) -> None:
    client, _ = _make_client()
    res = client.post(
        "/api/v1/workflows",
        json={"slug": "bad-wf", "name": "Bad WF", "graph": _sample_graph(bad_action)},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "action_denied_by_policy"


def test_create_workflow_validates_dag_structure() -> None:
    client, _ = _make_client()

    cycle_graph = {
        "nodes": [
            {
                "id": "a",
                "title": "A",
                "role": "R",
                "summary": "S",
                "node_type": "agent_step",
            },
            {
                "id": "b",
                "title": "B",
                "role": "R",
                "summary": "S",
                "node_type": "agent_step",
            },
            {
                "id": "gate",
                "title": "Gate",
                "role": "H",
                "summary": "S",
                "node_type": "approval_gate",
                "action_type": "patch:draft_review",
                "risk_level": "low",
            },
        ],
        "edges": [
            {"source": "a", "target": "b"},
            {"source": "b", "target": "a"},
        ],
    }
    cycle_res = client.post(
        "/api/v1/workflows",
        json={"slug": "cycle-wf", "name": "Cycle", "graph": cycle_graph},
    )
    assert cycle_res.status_code == 400
    assert cycle_res.json()["error"]["code"] == "workflow_graph_cycle"

    outgoing_gate = _sample_graph()
    outgoing_gate["edges"].append({"source": "approval_gate", "target": "planner"})
    out_res = client.post(
        "/api/v1/workflows",
        json={"slug": "out-gate", "name": "Out Gate", "graph": outgoing_gate},
    )
    assert out_res.status_code == 400
    assert out_res.json()["error"]["code"] == "invalid_workflow_graph"

    dup_node = _sample_graph()
    dup_node["nodes"].append(dup_node["nodes"][0])
    dup_res = client.post(
        "/api/v1/workflows",
        json={"slug": "dup-node", "name": "Dup", "graph": dup_node},
    )
    assert dup_res.status_code == 400

    unknown_edge = _sample_graph()
    unknown_edge["edges"].append({"source": "planner", "target": "missing"})
    unk_res = client.post(
        "/api/v1/workflows",
        json={"slug": "unk-edge", "name": "Unk", "graph": unknown_edge},
    )
    assert unk_res.status_code == 400


def test_workflow_run_idempotency_approval_redaction_and_cancel() -> None:
    client, repo = _make_client()

    create_res = client.post(
        "/api/v1/workflows",
        json={"slug": "release-flow", "name": "Release Flow", "graph": _sample_graph()},
    )
    assert create_res.status_code == 201
    assert client.get("/api/v1/workflows").json()["workflows"][0]["slug"] == "release-flow"
    assert client.get("/api/v1/workflows/release-flow").status_code == 200
    assert client.get("/api/v1/workflows/missing").status_code == 404

    run_res = client.post(
        "/api/v1/workflows/release-flow/runs",
        json={"idempotency_key": "idem-001"},
    )
    assert run_res.status_code == 201
    run_detail = run_res.json()
    assert run_detail["run"]["status"] == "paused"
    assert run_detail["run"]["idempotent_replay"] is False
    assert run_detail["run"]["checkpoint_json"]["execution_mode"] == "simulated_steps_live_gate"
    run_id = run_detail["run"]["id"]
    approval_id = run_detail["approvals"][0]["id"]

    replay_res = client.post(
        "/api/v1/workflows/release-flow/runs",
        json={"idempotency_key": "idem-001"},
    )
    assert replay_res.status_code == 200
    assert replay_res.json()["run"]["id"] == run_id
    assert replay_res.json()["run"]["idempotent_replay"] is True

    other_wf = client.post(
        "/api/v1/workflows",
        json={"slug": "other-flow", "name": "Other Flow", "graph": _sample_graph()},
    )
    assert other_wf.status_code == 201
    conflict_res = client.post(
        "/api/v1/workflows/other-flow/runs",
        json={"idempotency_key": "idem-001"},
    )
    assert conflict_res.status_code == 409
    assert conflict_res.json()["error"]["code"] == "idempotency_key_conflict"

    pending_list = client.get("/api/v1/approvals?status=pending")
    assert pending_list.status_code == 200
    assert len(pending_list.json()["approvals"]) == 1

    secret_token = "sk-testsecretvalue1234567890"
    decide_res = client.post(
        f"/api/v1/approvals/{approval_id}/decide",
        json={
            "decision": "approved",
            "decided_by": "owner",
            "note": f"Looks good, key={secret_token}",
        },
    )
    assert decide_res.status_code == 200
    decided = decide_res.json()
    assert decided["approval"]["status"] == "approved"
    assert decided["run"]["status"] == "succeeded"
    assert decided["audit_persisted"] is True
    assert secret_token not in (decided["approval"]["decision_note"] or "")

    approval_audit = [a for a in repo.audits if a.event_type == "workflow.approval_approved"][0]
    assert secret_token not in str(approval_audit.details_json)
    assert approval_audit.details_json is not None
    assert approval_audit.details_json["has_note"] is True

    double_decide = client.post(
        f"/api/v1/approvals/{approval_id}/decide",
        json={"decision": "rejected"},
    )
    assert double_decide.status_code == 409
    assert double_decide.json()["error"]["code"] == "approval_already_decided"

    second_run = client.post("/api/v1/workflows/release-flow/runs", json={})
    assert second_run.status_code == 201
    second_id = second_run.json()["run"]["id"]

    cancel_res = client.post(f"/api/v1/workflow-runs/{second_id}/cancel")
    assert cancel_res.status_code == 200
    assert cancel_res.json()["run"]["status"] == "cancelled"
    assert cancel_res.json()["approvals"][0]["status"] == "expired"

    assert client.post(f"/api/v1/workflow-runs/{second_id}/cancel").status_code == 409
    assert client.get("/api/v1/workflows/release-flow/runs?limit=5").status_code == 200
    assert client.get(f"/api/v1/workflow-runs/{second_id}").status_code == 200

    del_res = client.delete("/api/v1/workflows/release-flow")
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True
    assert client.delete("/api/v1/workflows/release-flow").status_code == 404
