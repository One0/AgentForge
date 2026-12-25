"""Read-only HTTP API routes for inspecting redacted audit_logs."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from agentforge_api.modules.audit.repository import AuditLogQuery, SqlAlchemyAuditRepository
from agentforge_api.modules.audit.schemas import AuditLogListResponse
from agentforge_api.modules.audit.service import AuditService

audit_router = APIRouter(tags=["audit"])

_IDENTIFIER_PATTERN = r"^[A-Za-z0-9._\-]{1,64}$"
_OUTCOME_PATTERN = r"^[A-Za-z0-9._\-]{1,32}$"


def get_audit_service() -> AuditService:
    return AuditService(SqlAlchemyAuditRepository())


AuditServiceDep = Annotated[AuditService, Depends(get_audit_service)]


@audit_router.get("/audit-logs", response_model=AuditLogListResponse)
def list_audit_logs(
    service: AuditServiceDep,
    event_type: Annotated[
        str | None,
        Query(min_length=1, max_length=64, pattern=_IDENTIFIER_PATTERN),
    ] = None,
    outcome: Annotated[
        str | None,
        Query(min_length=1, max_length=32, pattern=_OUTCOME_PATTERN),
    ] = None,
    resource_type: Annotated[
        str | None,
        Query(min_length=1, max_length=64, pattern=_IDENTIFIER_PATTERN),
    ] = None,
    correlation_id: Annotated[
        str | None,
        Query(min_length=1, max_length=64, pattern=_IDENTIFIER_PATTERN),
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> AuditLogListResponse:
    return service.list_logs(
        AuditLogQuery(
            event_type=event_type,
            outcome=outcome,
            resource_type=resource_type,
            correlation_id=correlation_id,
            limit=limit,
            offset=offset,
        )
    )
