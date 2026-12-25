"""MySQL 8.4 integration tests for daily UTC cloud usage aggregation."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import text

from agentforge_api.core.config import get_settings
from agentforge_api.core.database import get_db_session, reset_engine
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.providers.usage_repository import read_daily_cloud_usage


@pytest.mark.mysql_integration
def test_read_daily_cloud_usage_aggregates_cloud_rows_only() -> None:
    settings = get_settings()
    if not settings.mysql_password.get_secret_value().strip():
        pytest.fail("MYSQL_PASSWORD is not configured; cannot run mysql_integration tests.")

    reset_engine()
    now = datetime.now(UTC)
    suffix = uuid4().hex[:8]
    cloud_id = f"aaaa1111-1111-4111-8111-{suffix}0001"
    local_id = f"bbbb2222-2222-4222-8222-{suffix}0002"
    demo_id = f"cccc3333-3333-4333-8333-{suffix}0003"
    corr_id = f"it-budget-{suffix}"

    baseline = read_daily_cloud_usage(settings, now=now)
    assert baseline.persistent is True
    assert baseline.source == "mysql_audit_logs"

    gen = get_db_session()
    session = next(gen)
    try:
        session.add_all(
            [
                AuditLogRecord(
                    id=cloud_id,
                    event_type="model_gateway.generate",
                    actor_type="user",
                    actor_id="local-owner",
                    resource_type="provider",
                    resource_id="openai",
                    outcome="ok",
                    correlation_id=corr_id,
                    details_json={
                        "provider_type": "openai",
                        "is_local": False,
                        "is_demo": False,
                        "total_tokens": 1500,
                        "estimated_cost_usd": 0.0025,
                    },
                    created_at=now,
                ),
                AuditLogRecord(
                    id=local_id,
                    event_type="model_gateway.generate",
                    actor_type="user",
                    actor_id="local-owner",
                    resource_type="provider",
                    resource_id="lm-studio",
                    outcome="ok",
                    correlation_id=corr_id,
                    details_json={
                        "provider_type": "lm_studio",
                        "is_local": True,
                        "is_demo": False,
                        "total_tokens": 5000,
                        "estimated_cost_usd": 0.0,
                    },
                    created_at=now,
                ),
                AuditLogRecord(
                    id=demo_id,
                    event_type="model_gateway.generate",
                    actor_type="user",
                    actor_id="local-owner",
                    resource_type="provider",
                    resource_id="demo",
                    outcome="ok",
                    correlation_id=corr_id,
                    details_json={
                        "provider_type": "demo",
                        "is_local": True,
                        "is_demo": True,
                        "total_tokens": 2000,
                        "estimated_cost_usd": 0.0,
                    },
                    created_at=now,
                ),
            ]
        )
        session.commit()

        after = read_daily_cloud_usage(settings, now=now)
        assert after.persistent is True
        assert after.tokens_used - baseline.tokens_used == 1500
        assert round(after.estimated_cost_usd - baseline.estimated_cost_usd, 6) == 0.0025
        assert after.request_count - baseline.request_count == 1
    finally:
        session.execute(
            text("DELETE FROM audit_logs WHERE id IN (:c, :l, :d)"),
            {"c": cloud_id, "l": local_id, "d": demo_id},
        )
        session.commit()
        gen.close()
        reset_engine()
