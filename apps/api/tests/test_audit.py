"""Unit tests for the read-only Audit Logs API and read-time redaction."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from agentforge_api.main import create_app
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.audit.repository import AuditLogFacetValues, AuditLogQuery
from agentforge_api.modules.audit.router import get_audit_service
from agentforge_api.modules.audit.service import AuditService


class InMemoryAuditRepo:
    """In-memory fake implementing AuditLogRepository."""

    def __init__(self, records: list[AuditLogRecord]) -> None:
        self._records = list(records)

    def list_logs(self, query: AuditLogQuery) -> tuple[list[AuditLogRecord], int]:
        filtered = self._records
        if query.event_type is not None:
            filtered = [r for r in filtered if r.event_type == query.event_type]
        if query.outcome is not None:
            filtered = [r for r in filtered if r.outcome == query.outcome]
        if query.resource_type is not None:
            filtered = [r for r in filtered if r.resource_type == query.resource_type]
        if query.correlation_id is not None:
            filtered = [r for r in filtered if r.correlation_id == query.correlation_id]

        ordered = sorted(filtered, key=lambda r: (r.created_at, r.id), reverse=True)
        total = len(ordered)
        page = ordered[query.offset : query.offset + query.limit]
        return page, total

    def get_facets(self) -> AuditLogFacetValues:
        return AuditLogFacetValues(
            event_types=sorted({r.event_type for r in self._records}),
            outcomes=sorted({r.outcome for r in self._records}),
            resource_types=sorted({r.resource_type for r in self._records}),
        )


def _sample_records() -> list[AuditLogRecord]:
    base = datetime(2026, 12, 25, 17, 0, 0, tzinfo=UTC)
    return [
        AuditLogRecord(
            id="0001",
            event_type="model_gateway.provider_tested",
            actor_type="user",
            actor_id="local-owner",
            resource_type="provider",
            resource_id="lm-studio",
            outcome="ok",
            correlation_id="corr-gw-1",
            details_json={"latency_ms": 22, "api_key": "audit-redaction-check"},
            created_at=base,
        ),
        AuditLogRecord(
            id="0002",
            event_type="agent.dry_run",
            actor_type="user",
            actor_id="local-owner",
            resource_type="agent",
            resource_id="reviewer",
            outcome="ok",
            correlation_id="corr-agent-1",
            details_json={"is_demo": True, "nested": {"authorization": "placeholder-header"}},
            created_at=base + timedelta(seconds=10),
        ),
        AuditLogRecord(
            id="0003",
            event_type="workflow.approval_approved",
            actor_type="human",
            actor_id="owner",
            resource_type="approval",
            resource_id="app-1",
            outcome="approved",
            correlation_id="corr-wf-1",
            details_json=None,
            created_at=base + timedelta(seconds=20),
        ),
    ]


def _make_client() -> TestClient:
    app = create_app()
    repo = InMemoryAuditRepo(_sample_records())
    app.dependency_overrides[get_audit_service] = lambda: AuditService(repo)
    return TestClient(app)


def test_list_audit_logs_pagination_order_and_redaction() -> None:
    client = _make_client()

    page1 = client.get("/api/v1/audit-logs?limit=2&offset=0")
    assert page1.status_code == 200
    body1 = page1.json()
    assert body1["total"] == 3
    assert body1["limit"] == 2
    assert body1["offset"] == 0
    assert body1["has_more"] is True
    assert [item["id"] for item in body1["items"]] == ["0003", "0002"]
    assert body1["items"][0]["details_json"] is None
    assert body1["items"][1]["details_json"]["nested"]["authorization"] == "[REDACTED]"
    assert body1["facets"] == {
        "event_types": [
            "agent.dry_run",
            "model_gateway.provider_tested",
            "workflow.approval_approved",
        ],
        "outcomes": ["approved", "ok"],
        "resource_types": ["agent", "approval", "provider"],
    }

    page2 = client.get("/api/v1/audit-logs?limit=2&offset=2")
    assert page2.status_code == 200
    body2 = page2.json()
    assert body2["has_more"] is False
    assert [item["id"] for item in body2["items"]] == ["0001"]
    assert body2["items"][0]["details_json"]["api_key"] == "[REDACTED]"


def test_list_audit_logs_filters_all_dimensions() -> None:
    client = _make_client()

    by_event = client.get("/api/v1/audit-logs?event_type=agent.dry_run")
    assert by_event.status_code == 200
    assert [i["id"] for i in by_event.json()["items"]] == ["0002"]

    by_outcome = client.get("/api/v1/audit-logs?outcome=approved")
    assert by_outcome.status_code == 200
    assert [i["id"] for i in by_outcome.json()["items"]] == ["0003"]

    by_resource = client.get("/api/v1/audit-logs?resource_type=provider")
    assert by_resource.status_code == 200
    assert [i["id"] for i in by_resource.json()["items"]] == ["0001"]

    by_corr = client.get("/api/v1/audit-logs?correlation_id=corr-wf-1")
    assert by_corr.status_code == 200
    assert [i["id"] for i in by_corr.json()["items"]] == ["0003"]

    empty = client.get("/api/v1/audit-logs?resource_type=provider&outcome=approved")
    assert empty.status_code == 200
    assert empty.json()["total"] == 0
    assert empty.json()["items"] == []
    assert empty.json()["has_more"] is False


@pytest.mark.parametrize(
    "qs",
    [
        "event_type=bad%20value",
        "outcome=ok%3BDROP",
        "resource_type=agent%25",
        "correlation_id=bad%0Aline",
        "limit=0",
        "limit=101",
        "offset=-1",
        "offset=10001",
    ],
)
def test_list_audit_logs_rejects_invalid_query_params(qs: str) -> None:
    client = _make_client()
    res = client.get(f"/api/v1/audit-logs?{qs}")
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "validation_error"


def test_audit_logs_endpoint_is_strictly_read_only() -> None:
    client = _make_client()
    assert client.post("/api/v1/audit-logs", json={}).status_code == 405
    assert client.delete("/api/v1/audit-logs").status_code == 405
