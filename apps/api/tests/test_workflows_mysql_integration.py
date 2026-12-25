"""MySQL 8.4 integration tests for SqlAlchemyWorkflowRepository."""

from collections.abc import Generator
from uuid import uuid4

import pytest
from sqlalchemy import text

from agentforge_api.core.config import get_settings
from agentforge_api.core.database import get_db_session, reset_engine
from agentforge_api.core.errors import AppError
from agentforge_api.modules.audit.models import build_audit_log
from agentforge_api.modules.workflows.models import (
    ApprovalRecord,
    WorkflowRecord,
    WorkflowRunRecord,
)
from agentforge_api.modules.workflows.repository import SqlAlchemyWorkflowRepository


@pytest.fixture
def wf_repo() -> Generator[SqlAlchemyWorkflowRepository]:
    settings = get_settings()
    if not settings.mysql_password.get_secret_value().strip():
        pytest.fail("MYSQL_PASSWORD is not configured; cannot run mysql_integration tests.")
    reset_engine()
    try:
        yield SqlAlchemyWorkflowRepository()
    finally:
        reset_engine()


def _sample_graph() -> dict[str, object]:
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
                "action_type": "patch:draft_review",
                "risk_level": "low",
            },
        ],
        "edges": [{"source": "planner", "target": "approval_gate"}],
    }


@pytest.mark.mysql_integration
def test_workflow_repository_lifecycle_decisions_and_cascade(
    wf_repo: SqlAlchemyWorkflowRepository,
) -> None:
    suffix = uuid4().hex[:8]
    slug = f"it-wf-{suffix}"
    idem_a = f"it-idem-a-{suffix}"
    idem_b = f"it-idem-b-{suffix}"
    corr_a = f"it-corr-a-{suffix}"
    corr_b = f"it-corr-b-{suffix}"
    created_slug = False

    try:
        assert wf_repo.get_workflow_by_slug(slug) is None
        assert wf_repo.delete_workflow(slug) is False

        wf = wf_repo.create_workflow(
            WorkflowRecord(
                slug=slug,
                name="Integration Workflow",
                version=1,
                graph_json=_sample_graph(),
            )
        )
        created_slug = True
        assert wf.id
        assert wf_repo.get_workflow_by_id(wf.id) is not None
        assert any(item.slug == slug for item in wf_repo.list_workflows())

        with pytest.raises(AppError) as dup_wf:
            wf_repo.create_workflow(
                WorkflowRecord(
                    slug=slug,
                    name="Duplicate",
                    version=1,
                    graph_json=_sample_graph(),
                )
            )
        assert dup_wf.value.code == "workflow_slug_conflict"
        assert dup_wf.value.status_code == 409

        with pytest.raises(AppError) as bad_version:
            wf_repo.create_workflow(
                WorkflowRecord(
                    slug=f"it-bad-ver-{suffix}",
                    name="Bad Version",
                    version=0,
                    graph_json=_sample_graph(),
                )
            )
        assert bad_version.value.code == "constraint_violation"
        assert bad_version.value.status_code == 400

        run_a, app_a = wf_repo.create_paused_run(
            run=WorkflowRunRecord(
                workflow_id=wf.id,
                idempotency_key=idem_a,
                status="paused",
                checkpoint_json={
                    "execution_mode": "simulated_steps_live_gate",
                    "current_step_id": "approval_gate",
                    "node_statuses": {"planner": "completed", "approval_gate": "awaiting_approval"},
                    "correlation_id": corr_a,
                },
            ),
            approval=ApprovalRecord(
                workflow_run_id="",
                action_type="patch:draft_review",
                risk_level="low",
                status="pending",
            ),
            audit_entry=build_audit_log(
                event_type="workflow.run_paused_for_approval",
                actor_type="system",
                actor_id="workflow-engine",
                resource_type="workflow_run",
                outcome="pending",
                correlation_id=corr_a,
                details={"workflow_slug": slug},
            ),
        )
        assert run_a.id
        assert app_a.workflow_run_id == run_a.id
        assert wf_repo.get_run_by_idempotency_key(idem_a) is not None
        assert wf_repo.get_run_by_id(run_a.id) is not None
        assert len(wf_repo.list_runs_for_workflow(wf.id, limit=5)) == 1
        assert len(wf_repo.list_approvals(status="pending", workflow_run_id=run_a.id)) == 1

        with pytest.raises(AppError) as dup_idem:
            wf_repo.create_paused_run(
                run=WorkflowRunRecord(
                    workflow_id=wf.id,
                    idempotency_key=idem_a,
                    status="paused",
                    checkpoint_json={"current_step_id": "approval_gate"},
                ),
                approval=ApprovalRecord(
                    workflow_run_id="",
                    action_type="patch:draft_review",
                    risk_level="low",
                    status="pending",
                ),
                audit_entry=build_audit_log(
                    event_type="workflow.run_paused_for_approval",
                    actor_type="system",
                    actor_id="workflow-engine",
                    resource_type="workflow_run",
                    outcome="pending",
                    correlation_id=corr_a,
                ),
            )
        assert dup_idem.value.code == "idempotency_key_conflict"
        assert dup_idem.value.status_code == 409

        decided_app, decided_run, decided_slug = wf_repo.decide_approval(
            approval_id=app_a.id,
            decision="approved",
            decided_by="owner",
            sanitized_note="Approved in integration test",
            correlation_id=corr_a,
        )
        assert decided_slug == slug
        assert decided_app.status == "approved"
        assert decided_run.status == "succeeded"
        assert decided_run.finished_at is not None

        with pytest.raises(AppError) as double_dec:
            wf_repo.decide_approval(
                approval_id=app_a.id,
                decision="rejected",
                decided_by="owner",
                sanitized_note=None,
                correlation_id=corr_a,
            )
        assert double_dec.value.code == "approval_already_decided"
        assert double_dec.value.status_code == 409

        with pytest.raises(AppError) as missing_app:
            wf_repo.decide_approval(
                approval_id=f"missing-{suffix}",
                decision="approved",
                decided_by="owner",
                sanitized_note=None,
                correlation_id=corr_a,
            )
        assert missing_app.value.code == "approval_not_found"
        assert missing_app.value.status_code == 404

        run_b, _ = wf_repo.create_paused_run(
            run=WorkflowRunRecord(
                workflow_id=wf.id,
                idempotency_key=idem_b,
                status="paused",
                checkpoint_json={
                    "current_step_id": "approval_gate",
                    "node_statuses": {"planner": "completed", "approval_gate": "awaiting_approval"},
                    "correlation_id": corr_b,
                },
            ),
            approval=ApprovalRecord(
                workflow_run_id="",
                action_type="patch:draft_review",
                risk_level="low",
                status="pending",
            ),
            audit_entry=build_audit_log(
                event_type="workflow.run_paused_for_approval",
                actor_type="system",
                actor_id="workflow-engine",
                resource_type="workflow_run",
                outcome="pending",
                correlation_id=corr_b,
                details={"workflow_slug": slug},
            ),
        )
        cancelled_run, cancelled_apps, _ = wf_repo.cancel_run(
            run_id=run_b.id,
            correlation_id=corr_b,
        )
        assert cancelled_run.status == "cancelled"
        assert cancelled_apps[0].status == "expired"

        with pytest.raises(AppError) as missing_run:
            wf_repo.cancel_run(run_id=f"missing-{suffix}", correlation_id=corr_b)
        assert missing_run.value.code == "workflow_run_not_found"
        assert missing_run.value.status_code == 404

        with pytest.raises(AppError) as terminal_run:
            wf_repo.cancel_run(run_id=run_b.id, correlation_id=corr_b)
        assert terminal_run.value.code == "workflow_run_terminal"
        assert terminal_run.value.status_code == 409

        assert wf_repo.list_audit_events(correlation_ids=[], resource_ids=[]) == []

        audits = wf_repo.list_audit_events(
            correlation_ids=[corr_a, corr_b],
            resource_ids=[run_a.id, app_a.id, run_b.id],
            limit=10,
        )
        assert len(audits) >= 4
        assert any(a.event_type == "workflow.approval_approved" for a in audits)
        assert any(a.event_type == "workflow.run_cancelled" for a in audits)

        assert wf_repo.delete_workflow(slug) is True
        created_slug = False

        gen = get_db_session()
        session = next(gen)
        try:
            run_count = session.execute(
                text("SELECT COUNT(*) FROM workflow_runs WHERE workflow_id = :wid"),
                {"wid": wf.id},
            ).scalar_one()
            app_count = session.execute(
                text("SELECT COUNT(*) FROM approvals WHERE workflow_run_id IN (:ra, :rb)"),
                {"ra": run_a.id, "rb": run_b.id},
            ).scalar_one()
            audit_count = session.execute(
                text("SELECT COUNT(*) FROM audit_logs WHERE correlation_id IN (:ca, :cb)"),
                {"ca": corr_a, "cb": corr_b},
            ).scalar_one()
            assert run_count == 0
            assert app_count == 0
            assert audit_count >= 4
            session.execute(
                text("DELETE FROM audit_logs WHERE correlation_id IN (:ca, :cb)"),
                {"ca": corr_a, "cb": corr_b},
            )
            session.commit()
        finally:
            gen.close()
    finally:
        if created_slug:
            wf_repo.delete_workflow(slug)
