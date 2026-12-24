"""SQLAlchemy model for redacted audit trail entries."""

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, DateTime, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from agentforge_api.core.database import Base
from agentforge_api.core.redaction import redact_mapping


def _utc_now() -> datetime:
    return datetime.now(UTC)


class AuditLogRecord(Base):
    """Append-oriented security and orchestration audit record."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_resource_lookup", "resource_type", "resource_id"),
        {
            "mysql_engine": "InnoDB",
            "mysql_charset": "utf8mb4",
            "mysql_collate": "utf8mb4_unicode_ci",
        },
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    actor_type: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(128), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    correlation_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    details_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        index=True,
        server_default=text("CURRENT_TIMESTAMP"),
    )


def build_audit_log(
    *,
    event_type: str,
    actor_type: str,
    actor_id: str,
    resource_type: str,
    outcome: str,
    correlation_id: str,
    resource_id: str | None = None,
    details: Mapping[str, Any] | None = None,
) -> AuditLogRecord:
    """Create an AuditLogRecord with automatic secret redaction on details."""
    sanitized_details = redact_mapping(details) if details is not None else None
    return AuditLogRecord(
        event_type=event_type,
        actor_type=actor_type,
        actor_id=actor_id,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        correlation_id=correlation_id,
        details_json=sanitized_details,
    )
