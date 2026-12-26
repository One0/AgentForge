"""SQLAlchemy models for persistent Agent Teams, memberships, and run records."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from agentforge_api.core.database import Base
from agentforge_api.modules.agents import models as agent_models  # noqa: F401

_MYSQL_TABLE_OPTS: dict[str, str] = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_unicode_ci",
}


def _utc_now() -> datetime:
    return datetime.now(UTC)


class AgentTeamRecord(Base):
    """Persistent multi-agent team definition with explicit orchestration bounds."""

    __tablename__ = "agent_teams"
    __table_args__ = (
        CheckConstraint(
            "orchestration_mode IN ('sequential', 'supervisor')",
            name="ck_agent_teams_mode_valid",
        ),
        CheckConstraint(
            "max_turns >= 1 AND max_turns <= 12",
            name="ck_agent_teams_max_turns_range",
        ),
        CheckConstraint(
            "max_tokens_per_turn >= 1 AND max_tokens_per_turn <= 4096",
            name="ck_agent_teams_max_tokens_range",
        ),
        CheckConstraint(
            "timeout_seconds >= 1 AND timeout_seconds <= 120",
            name="ck_agent_teams_timeout_range",
        ),
        CheckConstraint("version >= 1", name="ck_agent_teams_version_positive"),
        _MYSQL_TABLE_OPTS,
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    orchestration_mode: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="sequential",
        server_default=text("'sequential'"),
    )
    max_turns: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=6,
        server_default=text("6"),
    )
    max_tokens_per_turn: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=512,
        server_default=text("512"),
    )
    timeout_seconds: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=30,
        server_default=text("30"),
    )
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
        server_default=text("CURRENT_TIMESTAMP"),
    )


class AgentTeamMemberRecord(Base):
    """Association row assigning a persisted Agent Studio definition to a team role."""

    __tablename__ = "agent_team_members"
    __table_args__ = (
        UniqueConstraint("team_id", "agent_id", name="uq_agent_team_members_team_agent"),
        CheckConstraint(
            "team_role IN ('lead', 'reviewer', 'specialist', 'verifier')",
            name="ck_agent_team_members_role_valid",
        ),
        CheckConstraint(
            "step_order >= 1 AND step_order <= 20",
            name="ck_agent_team_members_step_order_range",
        ),
        Index("ix_agent_team_members_team_order", "team_id", "step_order"),
        _MYSQL_TABLE_OPTS,
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    team_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "agent_teams.id",
            name="fk_agent_team_members_team_id_agent_teams",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    agent_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "agents.id",
            name="fk_agent_team_members_agent_id_agents",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    team_role: Mapped[str] = mapped_column(String(24), nullable=False)
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    is_required: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("1"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        server_default=text("CURRENT_TIMESTAMP"),
    )


class AgentTeamRunRecord(Base):
    """Redacted execution metadata for multi-agent team orchestration runs."""

    __tablename__ = "agent_team_runs"
    __table_args__ = (
        CheckConstraint(
            "orchestration_mode IN ('sequential', 'supervisor')",
            name="ck_agent_team_runs_mode_valid",
        ),
        CheckConstraint(
            "status IN ('succeeded', 'failed', 'denied')",
            name="ck_agent_team_runs_status_valid",
        ),
        CheckConstraint(
            "turns_executed >= 0",
            name="ck_agent_team_runs_turns_nonneg",
        ),
        Index("ix_agent_team_runs_team_created", "team_id", "created_at"),
        _MYSQL_TABLE_OPTS,
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    team_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "agent_teams.id",
            name="fk_agent_team_runs_team_id_agent_teams",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    orchestration_mode: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    is_demo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("1"),
    )
    total_prompt_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    total_completion_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    total_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    total_latency_ms: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    turns_executed: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    correlation_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    transcript_summary_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        index=True,
        server_default=text("CURRENT_TIMESTAMP"),
    )
