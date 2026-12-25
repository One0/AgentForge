"""MySQL 8.4 daily UTC cloud usage reader backed by audit_logs."""

import logging
import math
from collections.abc import Callable, Generator
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from agentforge_api.core.config import Settings
from agentforge_api.core.database import get_db_session
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.providers.budgets import DailyCloudUsage

logger = logging.getLogger("agentforge_api.model_gateway.usage")

SessionGeneratorFactory = Callable[[], Generator[Session]]
DailyUsageReader = Callable[[], DailyCloudUsage]

_LOCAL_PROVIDER_TYPES: frozenset[str] = frozenset({"demo", "lm_studio"})


def utc_day_bounds(now: datetime | None = None) -> tuple[datetime, datetime, str]:
    """Return [start, end) UTC datetimes and ISO date label for the given instant."""
    current = now.astimezone(UTC) if now is not None else datetime.now(UTC)
    day_start = datetime(current.year, current.month, current.day, tzinfo=UTC)
    day_end = day_start + timedelta(days=1)
    return day_start, day_end, day_start.date().isoformat()


def _safe_non_negative_int(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(value, 0)


def _safe_non_negative_float(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return 0.0
    parsed = float(value)
    if not math.isfinite(parsed):
        return 0.0
    return max(parsed, 0.0)


def read_daily_cloud_usage(
    settings: Settings,
    *,
    now: datetime | None = None,
    session_factory: SessionGeneratorFactory | None = None,
) -> DailyCloudUsage:
    """Aggregate today's UTC cloud token and estimated cost usage from audit_logs."""
    day_start, day_end, date_str = utc_day_bounds(now)
    if not settings.mysql_password.get_secret_value().strip():
        return DailyCloudUsage(
            date_utc=date_str,
            tokens_used=0,
            estimated_cost_usd=0.0,
            request_count=0,
            persistent=False,
            source="unavailable_db_unconfigured",
        )

    factory: SessionGeneratorFactory = session_factory or get_db_session
    gen = factory()
    session = next(gen)
    try:
        stmt = select(AuditLogRecord.details_json).where(
            AuditLogRecord.event_type == "model_gateway.generate",
            AuditLogRecord.outcome == "ok",
            AuditLogRecord.created_at >= day_start,
            AuditLogRecord.created_at < day_end,
        )
        rows = session.scalars(stmt).all()
        tokens_used = 0
        cost_sum = 0.0
        request_count = 0
        for details in rows:
            if not isinstance(details, dict):
                continue
            if details.get("is_demo") is True or details.get("is_local") is True:
                continue
            provider_type = details.get("provider_type")
            if isinstance(provider_type, str) and provider_type.lower() in _LOCAL_PROVIDER_TYPES:
                continue
            tokens_used += _safe_non_negative_int(details.get("total_tokens"))
            cost_sum += _safe_non_negative_float(details.get("estimated_cost_usd"))
            request_count += 1
        return DailyCloudUsage(
            date_utc=date_str,
            tokens_used=tokens_used,
            estimated_cost_usd=round(cost_sum, 6),
            request_count=request_count,
            persistent=True,
            source="mysql_audit_logs",
        )
    except SQLAlchemyError:
        logger.warning("Failed to aggregate daily cloud usage from audit_logs")
        return DailyCloudUsage(
            date_utc=date_str,
            tokens_used=0,
            estimated_cost_usd=0.0,
            request_count=0,
            persistent=False,
            source="unavailable_db_error",
        )
    finally:
        gen.close()
