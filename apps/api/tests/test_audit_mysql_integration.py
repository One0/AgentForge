"""MySQL 8.4 integration tests for SqlAlchemyAuditRepository."""

from collections.abc import Generator
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import text

from agentforge_api.core.config import get_settings
from agentforge_api.core.database import get_db_session, reset_engine
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.audit.repository import AuditLogQuery, SqlAlchemyAuditRepository
from agentforge_api.modules.audit.service import AuditService


@pytest.fixture
def audit_repo() -> Generator[SqlAlchemyAuditRepository]:
    settings = get_settings()
    if not settings.mysql_password.get_secret_value().strip():
        pytest.fail("MYSQL_PASSWORD is not configured; cannot run mysql_integration tests.")
    reset_engine()
    try:
        yield SqlAlchemyAuditRepository()
    finally:
        reset_engine()


@pytest.mark.mysql_integration
def test_audit_repository_filters_pagination_facets_and_redaction(
    audit_repo: SqlAlchemyAuditRepository,
) -> None:
    suffix = uuid4().hex[:8]
    event_a = f"it.audit.gw_{suffix}"
    event_b = f"it.audit.wf_{suffix}"
    corr_shared = f"it-audit-corr-{suffix}"
    corr_other = f"it-audit-other-{suffix}"
    same_ts = datetime(2026, 12, 25, 18, 0, 0, tzinfo=UTC)

    row_1_id = f"11111111-1111-4111-8111-{suffix}0001"
    row_2_id = f"22222222-2222-4222-8222-{suffix}0002"
    row_3_id = f"33333333-3333-4333-8333-{suffix}0003"
    inserted_ids = [row_1_id, row_2_id, row_3_id]

    gen = get_db_session()
    session = next(gen)
    try:
        session.add_all(
            [
                AuditLogRecord(
                    id=row_1_id,
                    event_type=event_a,
                    actor_type="user",
                    actor_id="local-owner",
                    resource_type="provider",
                    resource_id="lm-studio",
                    outcome="ok",
                    correlation_id=corr_shared,
                    details_json={"api_key": "audit-it-redaction-check", "latency_ms": 12},
                    created_at=same_ts,
                ),
                AuditLogRecord(
                    id=row_2_id,
                    event_type=event_a,
                    actor_type="user",
                    actor_id="local-owner",
                    resource_type="provider",
                    resource_id="openai",
                    outcome="denied",
                    correlation_id=corr_shared,
                    details_json={"reason": "cloud_egress_denied"},
                    created_at=same_ts,
                ),
                AuditLogRecord(
                    id=row_3_id,
                    event_type=event_b,
                    actor_type="human",
                    actor_id="owner",
                    resource_type="approval",
                    resource_id="app-it",
                    outcome="approved",
                    correlation_id=corr_other,
                    details_json={"has_note": False},
                    created_at=same_ts,
                ),
            ]
        )
        session.commit()

        service = AuditService(audit_repo)
        page1 = service.list_logs(AuditLogQuery(correlation_id=corr_shared, limit=1, offset=0))
        page2 = service.list_logs(AuditLogQuery(correlation_id=corr_shared, limit=1, offset=1))
        assert page1.total == 2
        assert page1.has_more is True
        assert page2.has_more is False
        assert [i.id for i in page1.items] == [row_2_id]
        assert [i.id for i in page2.items] == [row_1_id]
        assert page2.items[0].details_json is not None
        assert page2.items[0].details_json["api_key"] == "[REDACTED]"

        by_combo = audit_repo.list_logs(
            AuditLogQuery(
                event_type=event_b,
                outcome="approved",
                resource_type="approval",
                correlation_id=corr_other,
            )
        )
        assert by_combo[1] == 1
        assert by_combo[0][0].id == row_3_id

        facets = audit_repo.get_facets()
        assert event_a in facets.event_types
        assert event_b in facets.event_types
        assert "approved" in facets.outcomes
        assert "denied" in facets.outcomes
        assert "provider" in facets.resource_types
        assert "approval" in facets.resource_types
    finally:
        session.execute(
            text("DELETE FROM audit_logs WHERE id IN (:id1, :id2, :id3)"),
            {"id1": inserted_ids[0], "id2": inserted_ids[1], "id3": inserted_ids[2]},
        )
        session.commit()
        gen.close()
