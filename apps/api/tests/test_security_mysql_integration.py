"""MySQL 8.4 integration test verifying Security Center aggregate telemetry and cleanup."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import delete

from agentforge_api.core.database import get_db_session
from agentforge_api.modules.audit.models import AuditLogRecord, build_audit_log
from agentforge_api.modules.auth.models import (
    AuthLoginAttemptRecord,
    AuthSessionRecord,
    UserRecord,
)
from agentforge_api.modules.security.repository import (
    SqlAlchemySecurityTelemetryRepository,
)


@pytest.mark.mysql_integration
def test_security_telemetry_aggregates_and_hides_pii() -> None:
    now = datetime.now(UTC)
    repo = SqlAlchemySecurityTelemetryRepository()
    baseline_counts, _ = repo.collect(now=now, recent_limit=5)

    suffix = uuid4().hex[:10]
    user_id = str(uuid4())
    active_session_id = str(uuid4())
    revoked_session_id = str(uuid4())
    attempt_id = str(uuid4())
    audit_id = str(uuid4())
    corr_id = f"sec-itest-{suffix}"

    gen = get_db_session()
    session = next(gen)
    try:
        session.add(
            UserRecord(
                id=user_id,
                username=f"sec_itest_{suffix}",
                display_name="Security Integration Test User",
                password_hash="scrypt$test$hash",
                role="viewer",
                is_active=True,
                failed_login_count=5,
                locked_until=now + timedelta(minutes=15),
            )
        )
        session.flush()
        session.add(
            AuthSessionRecord(
                id=active_session_id,
                user_id=user_id,
                token_hash=f"a{suffix}".ljust(64, "0"),
                ip_address="127.0.0.1",
                created_at=now,
                last_seen_at=now,
                expires_at=now + timedelta(hours=1),
                revoked_at=None,
            )
        )
        session.add(
            AuthSessionRecord(
                id=revoked_session_id,
                user_id=user_id,
                token_hash=f"b{suffix}".ljust(64, "1"),
                ip_address="127.0.0.1",
                created_at=now,
                last_seen_at=now,
                expires_at=now + timedelta(hours=1),
                revoked_at=now,
            )
        )
        session.add(
            AuthLoginAttemptRecord(
                id=attempt_id,
                ip_address="127.0.0.1",
                username_norm=f"sec_itest_{suffix}",
                succeeded=False,
                attempted_at=now - timedelta(minutes=2),
            )
        )
        audit_row = build_audit_log(
            event_type="security.itest",
            actor_type="user",
            actor_id=f"sec_itest_{suffix}",
            resource_type="security",
            resource_id=user_id,
            outcome="denied",
            correlation_id=corr_id,
            details={"secret_key": "must_never_be_exposed"},
        )
        audit_row.id = audit_id
        session.add(audit_row)
        session.commit()

        after_counts, recent_alerts = repo.collect(now=now, recent_limit=5)
        assert after_counts.active_sessions == baseline_counts.active_sessions + 1
        assert after_counts.locked_accounts == baseline_counts.locked_accounts + 1
        assert after_counts.failed_logins_24h == baseline_counts.failed_logins_24h + 1
        assert after_counts.security_alerts_24h == baseline_counts.security_alerts_24h + 1
        assert any(alert.correlation_id == corr_id for alert in recent_alerts)
        serialized = " ".join(str(alert.model_dump()) for alert in recent_alerts)
        assert f"sec_itest_{suffix}" not in serialized
        assert "must_never_be_exposed" not in serialized
    finally:
        session.execute(delete(AuditLogRecord).where(AuditLogRecord.id == audit_id))
        session.execute(
            delete(AuthLoginAttemptRecord).where(AuthLoginAttemptRecord.id == attempt_id)
        )
        session.execute(
            delete(AuthSessionRecord).where(
                AuthSessionRecord.id.in_([active_session_id, revoked_session_id])
            )
        )
        session.execute(delete(UserRecord).where(UserRecord.id == user_id))
        session.commit()
        gen.close()
