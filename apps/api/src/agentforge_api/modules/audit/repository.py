"""Read-only SQLAlchemy repository for audit_logs filtering and pagination."""

import logging
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Protocol

from sqlalchemy import desc, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from agentforge_api.core.database import get_db_session
from agentforge_api.core.errors import AppError
from agentforge_api.modules.audit.models import AuditLogRecord

logger = logging.getLogger("agentforge_api.audit.repository")


@dataclass(frozen=True)
class AuditLogQuery:
    event_type: str | None = None
    outcome: str | None = None
    resource_type: str | None = None
    correlation_id: str | None = None
    limit: int = 25
    offset: int = 0


@dataclass(frozen=True)
class AuditLogFacetValues:
    event_types: list[str]
    outcomes: list[str]
    resource_types: list[str]


@contextmanager
def _session_scope() -> Generator[Session]:
    gen = get_db_session()
    session = next(gen)
    try:
        yield session
    finally:
        gen.close()


class AuditLogRepository(Protocol):
    def list_logs(self, query: AuditLogQuery) -> tuple[list[AuditLogRecord], int]: ...

    def get_facets(self) -> AuditLogFacetValues: ...


class SqlAlchemyAuditRepository:
    """MySQL 8.4 read-only repository for audit_logs."""

    def list_logs(self, query: AuditLogQuery) -> tuple[list[AuditLogRecord], int]:
        conditions: list[ColumnElement[bool]] = []
        if query.event_type is not None:
            conditions.append(AuditLogRecord.event_type == query.event_type)
        if query.outcome is not None:
            conditions.append(AuditLogRecord.outcome == query.outcome)
        if query.resource_type is not None:
            conditions.append(AuditLogRecord.resource_type == query.resource_type)
        if query.correlation_id is not None:
            conditions.append(AuditLogRecord.correlation_id == query.correlation_id)

        try:
            with _session_scope() as session:
                count_stmt = select(func.count()).select_from(AuditLogRecord)
                items_stmt = select(AuditLogRecord)
                if conditions:
                    count_stmt = count_stmt.where(*conditions)
                    items_stmt = items_stmt.where(*conditions)

                total = int(session.execute(count_stmt).scalar_one())
                items_stmt = (
                    items_stmt.order_by(desc(AuditLogRecord.created_at), desc(AuditLogRecord.id))
                    .limit(query.limit)
                    .offset(query.offset)
                )
                items = list(session.scalars(items_stmt).all())
                return items, total
        except SQLAlchemyError as exc:
            logger.exception("Failed to list audit logs")
            raise AppError(
                code="database_unavailable",
                message="Audit log database is currently unavailable.",
                status_code=503,
            ) from exc

    def get_facets(self) -> AuditLogFacetValues:
        try:
            with _session_scope() as session:
                event_types = sorted(
                    session.scalars(select(AuditLogRecord.event_type).distinct()).all()
                )
                outcomes = sorted(session.scalars(select(AuditLogRecord.outcome).distinct()).all())
                resource_types = sorted(
                    session.scalars(select(AuditLogRecord.resource_type).distinct()).all()
                )
                return AuditLogFacetValues(
                    event_types=event_types,
                    outcomes=outcomes,
                    resource_types=resource_types,
                )
        except SQLAlchemyError as exc:
            logger.exception("Failed to load audit log facets")
            raise AppError(
                code="database_unavailable",
                message="Audit log database is currently unavailable.",
                status_code=503,
            ) from exc
