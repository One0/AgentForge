"""Read-only aggregate security telemetry repository (zero PII or payload leakage)."""

from collections.abc import Callable, Generator
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime, timedelta
from typing import Protocol

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from agentforge_api.core.database import get_db_session
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.auth.models import (
    AuthLoginAttemptRecord,
    AuthSessionRecord,
    UserRecord,
)
from agentforge_api.modules.security.schemas import (
    SecurityAlertEvent,
    SecurityTelemetryCounts,
)

SECURITY_ALERT_OUTCOMES: tuple[str, ...] = (
    "denied",
    "blocked",
    "error",
    "failure",
    "rate_limited",
)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


@contextmanager
def _session_scope() -> Generator[Session]:
    gen = get_db_session()
    session = next(gen)
    try:
        yield session
    finally:
        gen.close()


class SecurityTelemetryRepository(Protocol):
    def collect(
        self,
        *,
        now: datetime,
        recent_limit: int = 5,
    ) -> tuple[SecurityTelemetryCounts, list[SecurityAlertEvent]]: ...


class SqlAlchemySecurityTelemetryRepository:
    """Queries aggregate counters and non-PII security alert headers from MySQL 8.4."""

    def __init__(
        self,
        session_factory: Callable[[], AbstractContextManager[Session]] = _session_scope,
    ) -> None:
        self._session_factory = session_factory

    def collect(
        self,
        *,
        now: datetime,
        recent_limit: int = 5,
    ) -> tuple[SecurityTelemetryCounts, list[SecurityAlertEvent]]:
        since_24h = now - timedelta(hours=24)
        with self._session_factory() as session:
            active_sessions = int(
                session.execute(
                    select(func.count())
                    .select_from(AuthSessionRecord)
                    .where(
                        AuthSessionRecord.revoked_at.is_(None),
                        AuthSessionRecord.expires_at > now,
                    )
                ).scalar_one()
            )
            locked_accounts = int(
                session.execute(
                    select(func.count())
                    .select_from(UserRecord)
                    .where(
                        UserRecord.locked_until.is_not(None),
                        UserRecord.locked_until > now,
                    )
                ).scalar_one()
            )
            failed_logins_24h = int(
                session.execute(
                    select(func.count())
                    .select_from(AuthLoginAttemptRecord)
                    .where(
                        AuthLoginAttemptRecord.succeeded.is_(False),
                        AuthLoginAttemptRecord.attempted_at >= since_24h,
                    )
                ).scalar_one()
            )
            security_alerts_24h = int(
                session.execute(
                    select(func.count())
                    .select_from(AuditLogRecord)
                    .where(
                        AuditLogRecord.outcome.in_(SECURITY_ALERT_OUTCOMES),
                        AuditLogRecord.created_at >= since_24h,
                    )
                ).scalar_one()
            )
            alert_rows = session.execute(
                select(
                    AuditLogRecord.event_type,
                    AuditLogRecord.outcome,
                    AuditLogRecord.resource_type,
                    AuditLogRecord.correlation_id,
                    AuditLogRecord.created_at,
                )
                .where(AuditLogRecord.outcome.in_(SECURITY_ALERT_OUTCOMES))
                .order_by(desc(AuditLogRecord.created_at), desc(AuditLogRecord.id))
                .limit(recent_limit)
            ).all()

        counts = SecurityTelemetryCounts(
            active_sessions=active_sessions,
            locked_accounts=locked_accounts,
            failed_logins_24h=failed_logins_24h,
            security_alerts_24h=security_alerts_24h,
        )
        events = [
            SecurityAlertEvent(
                event_type=row.event_type,
                outcome=row.outcome,
                resource_type=row.resource_type,
                correlation_id=row.correlation_id,
                created_at=_ensure_utc(row.created_at),
            )
            for row in alert_rows
        ]
        return counts, events
