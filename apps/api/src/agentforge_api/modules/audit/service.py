"""Application service for read-only audit log observability."""

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from agentforge_api.core.logging import correlation_id_var
from agentforge_api.core.redaction import redact_mapping
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.audit.repository import AuditLogQuery, AuditLogRepository
from agentforge_api.modules.audit.schemas import (
    AuditLogFacets,
    AuditLogItem,
    AuditLogListResponse,
)


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def _sanitize_details(raw_details: object) -> dict[str, Any] | None:
    if isinstance(raw_details, Mapping):
        return redact_mapping(raw_details)
    return None


def _to_item(record: AuditLogRecord) -> AuditLogItem:
    return AuditLogItem(
        id=record.id,
        event_type=record.event_type,
        actor_type=record.actor_type,
        actor_id=record.actor_id,
        resource_type=record.resource_type,
        resource_id=record.resource_id,
        outcome=record.outcome,
        correlation_id=record.correlation_id,
        details_json=_sanitize_details(record.details_json),
        created_at=_ensure_utc(record.created_at),
    )


class AuditService:
    """Read-only domain service exposing redacted audit_logs entries."""

    def __init__(self, repo: AuditLogRepository) -> None:
        self._repo = repo

    def list_logs(self, query: AuditLogQuery) -> AuditLogListResponse:
        records, total = self._repo.list_logs(query)
        facets = self._repo.get_facets()
        items = [_to_item(record) for record in records]
        return AuditLogListResponse(
            items=items,
            total=total,
            limit=query.limit,
            offset=query.offset,
            has_more=(query.offset + len(items)) < total,
            facets=AuditLogFacets(
                event_types=facets.event_types,
                outcomes=facets.outcomes,
                resource_types=facets.resource_types,
            ),
            correlation_id=correlation_id_var.get(),
        )
