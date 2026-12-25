"""Unit tests for SqlAlchemyAuditRepository filtering, facets, and error mapping."""

from collections.abc import Callable, Generator
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy.exc import SQLAlchemyError

from agentforge_api.core.errors import AppError
from agentforge_api.modules.audit import repository as audit_repo_mod
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.audit.repository import AuditLogQuery, SqlAlchemyAuditRepository


class _FakeExecuteResult:
    def __init__(self, scalar_val: Any) -> None:
        self._scalar_val = scalar_val

    def scalar_one(self) -> Any:
        return self._scalar_val


class _FakeScalarResult:
    def __init__(self, items: list[Any]) -> None:
        self._items = items

    def all(self) -> list[Any]:
        return list(self._items)


class _FakeSession:
    def __init__(
        self,
        *,
        execute_values: list[Any] | None = None,
        scalar_results: list[list[Any]] | None = None,
        raise_exc: Exception | None = None,
    ) -> None:
        self._execute_values = list(execute_values or [])
        self._scalar_results = list(scalar_results or [])
        self._raise_exc = raise_exc

    def execute(self, _stmt: Any) -> _FakeExecuteResult:
        if self._raise_exc is not None:
            raise self._raise_exc
        val = self._execute_values.pop(0) if self._execute_values else 0
        return _FakeExecuteResult(val)

    def scalars(self, _stmt: Any) -> _FakeScalarResult:
        if self._raise_exc is not None:
            raise self._raise_exc
        items = self._scalar_results.pop(0) if self._scalar_results else []
        return _FakeScalarResult(items)


def _patch_session(monkeypatch: pytest.MonkeyPatch, session: _FakeSession) -> None:
    def _fake_get_db_session() -> Generator[_FakeSession]:
        yield session

    monkeypatch.setattr(audit_repo_mod, "get_db_session", _fake_get_db_session)


def test_audit_repository_list_and_facets_happy_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = SqlAlchemyAuditRepository()
    sample = AuditLogRecord(
        id="aud-1",
        event_type="agent.created",
        actor_type="user",
        actor_id="local-owner",
        resource_type="agent",
        resource_id="a-1",
        outcome="ok",
        correlation_id="corr-1",
        details_json={"slug": "reviewer"},
        created_at=datetime.now(UTC),
    )

    _patch_session(monkeypatch, _FakeSession(execute_values=[1], scalar_results=[[sample]]))
    items, total = repo.list_logs(AuditLogQuery())
    assert total == 1
    assert items == [sample]

    _patch_session(monkeypatch, _FakeSession(execute_values=[1], scalar_results=[[sample]]))
    filtered_items, filtered_total = repo.list_logs(
        AuditLogQuery(
            event_type="agent.created",
            outcome="ok",
            resource_type="agent",
            correlation_id="corr-1",
            limit=10,
            offset=0,
        )
    )
    assert filtered_total == 1
    assert filtered_items == [sample]

    _patch_session(
        monkeypatch,
        _FakeSession(
            scalar_results=[
                ["workflow.approval_approved", "agent.created"],
                ["ok", "approved"],
                ["agent", "approval"],
            ]
        ),
    )
    facets = repo.get_facets()
    assert facets.event_types == ["agent.created", "workflow.approval_approved"]
    assert facets.outcomes == ["approved", "ok"]
    assert facets.resource_types == ["agent", "approval"]


def test_audit_repository_maps_sqlalchemy_error_to_503(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = SqlAlchemyAuditRepository()
    _patch_session(monkeypatch, _FakeSession(raise_exc=SQLAlchemyError("boom")))

    calls: list[Callable[[], object]] = [
        lambda: repo.list_logs(AuditLogQuery()),
        lambda: repo.get_facets(),
    ]
    for call in calls:
        with pytest.raises(AppError) as exc_info:
            call()
        assert exc_info.value.status_code == 503
        assert exc_info.value.code == "database_unavailable"
