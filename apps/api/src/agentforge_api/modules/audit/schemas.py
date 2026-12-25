"""Pydantic contracts for the read-only Audit Logs Explorer API."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class AuditLogItem(BaseModel):
    id: str
    event_type: str
    actor_type: str
    actor_id: str
    resource_type: str
    resource_id: str | None
    outcome: str
    correlation_id: str
    details_json: dict[str, Any] | None
    created_at: datetime


class AuditLogFacets(BaseModel):
    event_types: list[str]
    outcomes: list[str]
    resource_types: list[str]


class AuditLogListResponse(BaseModel):
    items: list[AuditLogItem]
    total: int
    limit: int
    offset: int
    has_more: bool
    facets: AuditLogFacets
    correlation_id: str
