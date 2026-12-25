"""Unit tests for SqlAlchemyWorkflowRepository error mapping and transitions."""

from collections.abc import Callable, Generator
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError

from agentforge_api.core.errors import AppError
from agentforge_api.modules.audit.models import AuditLogRecord, build_audit_log
from agentforge_api.modules.workflows import repository as wf_repo_mod
from agentforge_api.modules.workflows.models import (
    ApprovalRecord,
    WorkflowRecord,
    WorkflowRunRecord,
)
from agentforge_api.modules.workflows.repository import (
    SqlAlchemyWorkflowRepository,
    _classify_constraint_error,
)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _make_workflow(wf_id: str = "wf-1", slug: str = "demo-wf") -> WorkflowRecord:
    return WorkflowRecord(
        id=wf_id,
        slug=slug,
        name="Demo Workflow",
        version=1,
        graph_json={"nodes": [], "edges": []},
        created_at=_utc_now(),
    )


def _make_run(
    run_id: str = "run-1",
    workflow_id: str = "wf-1",
    status: str = "paused",
) -> WorkflowRunRecord:
    return WorkflowRunRecord(
        id=run_id,
        workflow_id=workflow_id,
        idempotency_key="idem-1",
        status=status,
        checkpoint_json={
            "current_step_id": "approval_gate",
            "node_statuses": {"approval_gate": "awaiting_approval"},
        },
        started_at=_utc_now(),
    )


def _make_approval(
    approval_id: str = "app-1",
    run_id: str = "run-1",
    status: str = "pending",
) -> ApprovalRecord:
    return ApprovalRecord(
        id=approval_id,
        workflow_run_id=run_id,
        action_type="patch:draft_review",
        risk_level="low",
        status=status,
        created_at=_utc_now(),
    )


def _make_audit(audit_id: str = "aud-1") -> AuditLogRecord:
    record = build_audit_log(
        event_type="workflow.run_paused_for_approval",
        actor_type="system",
        actor_id="workflow-engine",
        resource_type="workflow_run",
        outcome="pending",
        correlation_id="corr-1",
        details={"workflow_slug": "demo-wf"},
    )
    record.id = audit_id
    record.created_at = _utc_now()
    return record


class _FakeScalarResult:
    def __init__(self, items: list[Any]) -> None:
        self._items = items

    def first(self) -> Any:
        return self._items[0] if self._items else None

    def all(self) -> list[Any]:
        return list(self._items)


class _FakeSession:
    def __init__(
        self,
        *,
        scalar_results: list[list[Any]] | None = None,
        get_results: list[Any] | None = None,
        raise_on_query: Exception | None = None,
        raise_on_commit: Exception | None = None,
    ) -> None:
        self._scalar_results = list(scalar_results or [])
        self._get_results = list(get_results or [])
        self._raise_on_query = raise_on_query
        self._raise_on_commit = raise_on_commit
        self.committed = False
        self.added: list[Any] = []
        self.deleted: list[Any] = []

    def scalars(self, _stmt: Any) -> _FakeScalarResult:
        if self._raise_on_query is not None:
            raise self._raise_on_query
        items = self._scalar_results.pop(0) if self._scalar_results else []
        return _FakeScalarResult(items)

    def get(self, _model: Any, _ident: Any) -> Any:
        if self._raise_on_query is not None:
            raise self._raise_on_query
        return self._get_results.pop(0) if self._get_results else None

    def add(self, obj: Any) -> None:
        if self._raise_on_query is not None:
            raise self._raise_on_query
        self.added.append(obj)

    def flush(self) -> None:
        if self._raise_on_query is not None:
            raise self._raise_on_query

    def commit(self) -> None:
        if self._raise_on_commit is not None:
            raise self._raise_on_commit
        self.committed = True

    def refresh(self, _obj: Any) -> None:
        return None

    def delete(self, obj: Any) -> None:
        self.deleted.append(obj)


def _patch_session(monkeypatch: pytest.MonkeyPatch, session: _FakeSession) -> None:
    def _fake_get_db_session() -> Generator[_FakeSession]:
        yield session

    monkeypatch.setattr(wf_repo_mod, "get_db_session", _fake_get_db_session)


def test_classify_constraint_error_variants() -> None:
    dup = IntegrityError("INSERT", {}, Exception(1062, "Duplicate entry"))
    dup_err = _classify_constraint_error(dup, conflict_code="dup", conflict_message="exists")
    assert dup_err is not None
    assert dup_err.status_code == 409
    assert dup_err.code == "dup"

    empty_orig = IntegrityError("INSERT", {}, Exception())
    empty_err = _classify_constraint_error(
        empty_orig,
        conflict_code="dup",
        conflict_message="exists",
    )
    assert empty_err is not None
    assert empty_err.status_code == 409

    check_exc = OperationalError("INSERT", {}, Exception(3819, "Check constraint violated"))
    check_err = _classify_constraint_error(
        check_exc,
        conflict_code="dup",
        conflict_message="exists",
    )
    assert check_err is not None
    assert check_err.status_code == 400
    assert check_err.code == "constraint_violation"

    conn_exc = OperationalError("SELECT 1", {}, Exception(2003, "Can't connect"))
    assert (
        _classify_constraint_error(conn_exc, conflict_code="dup", conflict_message="exists") is None
    )


def test_workflow_repository_happy_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = SqlAlchemyWorkflowRepository()
    wf = _make_workflow()
    run = _make_run()
    approval = _make_approval()
    audit = _make_audit()

    _patch_session(monkeypatch, _FakeSession(scalar_results=[[wf]]))
    assert repo.list_workflows() == [wf]

    _patch_session(monkeypatch, _FakeSession(scalar_results=[[wf]]))
    assert repo.get_workflow_by_slug("demo-wf") is wf

    _patch_session(monkeypatch, _FakeSession(get_results=[wf]))
    assert repo.get_workflow_by_id("wf-1") is wf

    create_session = _FakeSession()
    _patch_session(monkeypatch, create_session)
    assert repo.create_workflow(wf) is wf
    assert create_session.committed is True

    _patch_session(monkeypatch, _FakeSession(scalar_results=[[]]))
    assert repo.delete_workflow("missing") is False

    del_session = _FakeSession(scalar_results=[[wf]])
    _patch_session(monkeypatch, del_session)
    assert repo.delete_workflow("demo-wf") is True
    assert del_session.deleted == [wf]

    _patch_session(monkeypatch, _FakeSession(scalar_results=[[run]]))
    assert repo.get_run_by_idempotency_key("idem-1") is run

    _patch_session(monkeypatch, _FakeSession(get_results=[run]))
    assert repo.get_run_by_id("run-1") is run

    _patch_session(monkeypatch, _FakeSession(scalar_results=[[run]]))
    assert repo.list_runs_for_workflow("wf-1", limit=5) == [run]

    paused_session = _FakeSession()
    _patch_session(monkeypatch, paused_session)
    created_run, created_app = repo.create_paused_run(
        run=run,
        approval=approval,
        audit_entry=audit,
    )
    assert created_run is run
    assert created_app.workflow_run_id == "run-1"
    assert audit.resource_id == "run-1"
    assert paused_session.committed is True

    _patch_session(monkeypatch, _FakeSession(scalar_results=[[approval]]))
    assert repo.list_approvals() == [approval]

    _patch_session(monkeypatch, _FakeSession(scalar_results=[[approval]]))
    assert repo.list_approvals(status="pending", workflow_run_id="run-1", limit=5) == [approval]

    assert repo.list_audit_events(correlation_ids=[], resource_ids=[]) == []
    _patch_session(monkeypatch, _FakeSession(scalar_results=[[audit]]))
    assert repo.list_audit_events(correlation_ids=["corr-1"], resource_ids=["run-1"]) == [audit]


def test_workflow_repository_decision_and_cancel_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = SqlAlchemyWorkflowRepository()

    _patch_session(monkeypatch, _FakeSession(scalar_results=[[]]))
    with pytest.raises(AppError) as missing_app:
        repo.decide_approval(
            approval_id="app-1",
            decision="approved",
            decided_by="owner",
            sanitized_note=None,
            correlation_id="corr-1",
        )
    assert missing_app.value.code == "approval_not_found"

    _patch_session(monkeypatch, _FakeSession(scalar_results=[[_make_approval()], []]))
    with pytest.raises(AppError) as missing_run:
        repo.decide_approval(
            approval_id="app-1",
            decision="approved",
            decided_by="owner",
            sanitized_note=None,
            correlation_id="corr-1",
        )
    assert missing_run.value.code == "workflow_run_not_found"

    _patch_session(
        monkeypatch,
        _FakeSession(scalar_results=[[_make_approval(status="approved")], [_make_run()]]),
    )
    with pytest.raises(AppError) as already_decided:
        repo.decide_approval(
            approval_id="app-1",
            decision="rejected",
            decided_by="owner",
            sanitized_note=None,
            correlation_id="corr-1",
        )
    assert already_decided.value.code == "approval_already_decided"

    _patch_session(
        monkeypatch,
        _FakeSession(scalar_results=[[_make_approval()], [_make_run(status="cancelled")]]),
    )
    with pytest.raises(AppError) as not_paused:
        repo.decide_approval(
            approval_id="app-1",
            decision="approved",
            decided_by="owner",
            sanitized_note=None,
            correlation_id="corr-1",
        )
    assert not_paused.value.code == "workflow_run_not_paused"

    decide_session = _FakeSession(
        scalar_results=[[_make_approval()], [_make_run()]],
        get_results=[_make_workflow()],
    )
    _patch_session(monkeypatch, decide_session)
    app_out, run_out, wf_slug = repo.decide_approval(
        approval_id="app-1",
        decision="approved",
        decided_by="owner",
        sanitized_note="Verified",
        correlation_id="corr-1",
    )
    assert wf_slug == "demo-wf"
    assert app_out.status == "approved"
    assert run_out.status == "succeeded"
    assert decide_session.committed is True

    _patch_session(monkeypatch, _FakeSession(scalar_results=[[]]))
    with pytest.raises(AppError) as cancel_missing:
        repo.cancel_run(run_id="run-1", correlation_id="corr-1")
    assert cancel_missing.value.code == "workflow_run_not_found"

    _patch_session(monkeypatch, _FakeSession(scalar_results=[[_make_run(status="succeeded")]]))
    with pytest.raises(AppError) as cancel_terminal:
        repo.cancel_run(run_id="run-1", correlation_id="corr-1")
    assert cancel_terminal.value.code == "workflow_run_terminal"

    cancel_session = _FakeSession(
        scalar_results=[[_make_run()], [_make_approval(status="pending")]],
        get_results=[_make_workflow()],
    )
    _patch_session(monkeypatch, cancel_session)
    cancelled_run, cancelled_apps, cancel_slug = repo.cancel_run(
        run_id="run-1",
        correlation_id="corr-1",
    )
    assert cancel_slug == "demo-wf"
    assert cancelled_run.status == "cancelled"
    assert cancelled_apps[0].status == "expired"
    assert cancel_session.committed is True


def test_workflow_repository_error_mapping(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = SqlAlchemyWorkflowRepository()
    db_exc = SQLAlchemyError("db unavailable")

    _patch_session(monkeypatch, _FakeSession(raise_on_query=db_exc))
    calls: list[Callable[[], object]] = [
        lambda: repo.list_workflows(),
        lambda: repo.get_workflow_by_slug("s"),
        lambda: repo.get_workflow_by_id("id"),
        lambda: repo.create_workflow(_make_workflow()),
        lambda: repo.delete_workflow("s"),
        lambda: repo.get_run_by_idempotency_key("k"),
        lambda: repo.get_run_by_id("id"),
        lambda: repo.list_runs_for_workflow("wf-1"),
        lambda: repo.create_paused_run(
            run=_make_run(),
            approval=_make_approval(),
            audit_entry=_make_audit(),
        ),
        lambda: repo.list_approvals(),
        lambda: repo.decide_approval(
            approval_id="app-1",
            decision="approved",
            decided_by="owner",
            sanitized_note=None,
            correlation_id="corr-1",
        ),
        lambda: repo.cancel_run(run_id="run-1", correlation_id="corr-1"),
        lambda: repo.list_audit_events(correlation_ids=["c"], resource_ids=[]),
    ]
    for call in calls:
        with pytest.raises(AppError) as exc_info:
            call()
        assert exc_info.value.status_code == 503
        assert exc_info.value.code == "database_unavailable"

    op_check = OperationalError("INSERT", {}, Exception(3819, "Check constraint violated"))
    op_conn = OperationalError("INSERT", {}, Exception(2003, "Lost connection"))
    dup = IntegrityError("INSERT", {}, Exception(1062, "Duplicate entry"))

    for exc, expected_code, expected_status in (
        (op_check, "constraint_violation", 400),
        (op_conn, "database_unavailable", 503),
        (dup, "workflow_slug_conflict", 409),
    ):
        _patch_session(monkeypatch, _FakeSession(raise_on_commit=exc))
        with pytest.raises(AppError) as wf_exc:
            repo.create_workflow(_make_workflow())
        assert wf_exc.value.code == expected_code
        assert wf_exc.value.status_code == expected_status

    for exc, expected_code, expected_status in (
        (op_check, "constraint_violation", 400),
        (op_conn, "database_unavailable", 503),
        (dup, "idempotency_key_conflict", 409),
    ):
        _patch_session(monkeypatch, _FakeSession(raise_on_commit=exc))
        with pytest.raises(AppError) as run_exc:
            repo.create_paused_run(
                run=_make_run(),
                approval=_make_approval(),
                audit_entry=_make_audit(),
            )
        assert run_exc.value.code == expected_code
        assert run_exc.value.status_code == expected_status

    for exc, expected_code, expected_status in (
        (op_check, "constraint_violation", 400),
        (op_conn, "database_unavailable", 503),
        (dup, "approval_conflict", 409),
    ):
        _patch_session(
            monkeypatch,
            _FakeSession(
                scalar_results=[[_make_approval()], [_make_run()]],
                get_results=[_make_workflow()],
                raise_on_commit=exc,
            ),
        )
        with pytest.raises(AppError) as dec_exc:
            repo.decide_approval(
                approval_id="app-1",
                decision="approved",
                decided_by="owner",
                sanitized_note=None,
                correlation_id="corr-1",
            )
        assert dec_exc.value.code == expected_code
        assert dec_exc.value.status_code == expected_status
