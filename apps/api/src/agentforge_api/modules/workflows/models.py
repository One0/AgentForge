"""SQLAlchemy models for workflows, durable runs, and Human Approval Gates."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from agentforge_api.core.database import Base
from agentforge_api.modules.audit import models as audit_models  # noqa: F401

_MYSQL_TABLE_OPTS: dict[str, str] = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_unicode_ci",
}


def _utc_now() -> datetime:
    return datetime.now(UTC)


class WorkflowRecord(Base):
    """Versioned workflow DAG definition."""

    __tablename__ = "workflows"
    __table_args__ = (
        CheckConstraint("version >= 1", name="ck_workflows_version_positive"),
        _MYSQL_TABLE_OPTS,
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
    graph_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        server_default=text("CURRENT_TIMESTAMP"),
    )


class WorkflowRunRecord(Base):
    """Durable workflow execution state machine with idempotency key and checkpoints."""

    __tablename__ = "workflow_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending','running','paused','succeeded','failed','cancelled')",
            name="ck_workflow_runs_status_valid",
        ),
        Index("ix_workflow_runs_workflow_started", "workflow_id", "started_at"),
        _MYSQL_TABLE_OPTS,
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    workflow_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "workflows.id",
            name="fk_workflow_runs_workflow_id_workflows",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        unique=True,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    checkpoint_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        index=True,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ApprovalRecord(Base):
    """Human-in-the-loop Approval Gate linked to a workflow run."""

    __tablename__ = "approvals"
    __table_args__ = (
        CheckConstraint(
            "risk_level IN ('low','medium','high','critical')",
            name="ck_approvals_risk_level_valid",
        ),
        CheckConstraint(
            "status IN ('pending','approved','rejected','expired')",
            name="ck_approvals_status_valid",
        ),
        Index("ix_approvals_run_status", "workflow_run_id", "status"),
        _MYSQL_TABLE_OPTS,
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    workflow_run_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "workflow_runs.id",
            name="fk_approvals_workflow_run_id_workflow_runs",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    action_type: Mapped[str] = mapped_column(String(64), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    decided_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    decision_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        index=True,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
