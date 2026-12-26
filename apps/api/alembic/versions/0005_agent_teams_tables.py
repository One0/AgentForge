"""Create agent_teams, agent_team_members, and agent_team_runs tables."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_agent_teams_tables"
down_revision: str | None = "0004_auth_users_and_sessions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_MYSQL_OPTS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_unicode_ci",
}


def upgrade() -> None:
    op.create_table(
        "agent_teams",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "orchestration_mode",
            sa.String(length=24),
            server_default=sa.text("'sequential'"),
            nullable=False,
        ),
        sa.Column(
            "max_turns",
            sa.Integer(),
            server_default=sa.text("6"),
            nullable=False,
        ),
        sa.Column(
            "max_tokens_per_turn",
            sa.Integer(),
            server_default=sa.text("512"),
            nullable=False,
        ),
        sa.Column(
            "timeout_seconds",
            sa.Integer(),
            server_default=sa.text("30"),
            nullable=False,
        ),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "orchestration_mode IN ('sequential', 'supervisor')",
            name="ck_agent_teams_mode_valid",
        ),
        sa.CheckConstraint(
            "max_turns >= 1 AND max_turns <= 12",
            name="ck_agent_teams_max_turns_range",
        ),
        sa.CheckConstraint(
            "max_tokens_per_turn >= 1 AND max_tokens_per_turn <= 4096",
            name="ck_agent_teams_max_tokens_range",
        ),
        sa.CheckConstraint(
            "timeout_seconds >= 1 AND timeout_seconds <= 120",
            name="ck_agent_teams_timeout_range",
        ),
        sa.CheckConstraint("version >= 1", name="ck_agent_teams_version_positive"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug", name="uq_agent_teams_slug"),
        **_MYSQL_OPTS,
    )
    op.create_index("ix_agent_teams_slug", "agent_teams", ["slug"], unique=True)

    op.create_table(
        "agent_team_members",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("team_id", sa.String(length=36), nullable=False),
        sa.Column("agent_id", sa.String(length=36), nullable=False),
        sa.Column("team_role", sa.String(length=24), nullable=False),
        sa.Column("step_order", sa.Integer(), nullable=False),
        sa.Column(
            "is_required",
            sa.Boolean(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "team_role IN ('lead', 'reviewer', 'specialist', 'verifier')",
            name="ck_agent_team_members_role_valid",
        ),
        sa.CheckConstraint(
            "step_order >= 1 AND step_order <= 20",
            name="ck_agent_team_members_step_order_range",
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"],
            ["agents.id"],
            name="fk_agent_team_members_agent_id_agents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["team_id"],
            ["agent_teams.id"],
            name="fk_agent_team_members_team_id_agent_teams",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "team_id",
            "agent_id",
            name="uq_agent_team_members_team_agent",
        ),
        **_MYSQL_OPTS,
    )
    op.create_index(
        "ix_agent_team_members_team_id",
        "agent_team_members",
        ["team_id"],
        unique=False,
    )
    op.create_index(
        "ix_agent_team_members_agent_id",
        "agent_team_members",
        ["agent_id"],
        unique=False,
    )
    op.create_index(
        "ix_agent_team_members_team_order",
        "agent_team_members",
        ["team_id", "step_order"],
        unique=False,
    )

    op.create_table(
        "agent_team_runs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("team_id", sa.String(length=36), nullable=False),
        sa.Column("orchestration_mode", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column(
            "is_demo",
            sa.Boolean(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column(
            "total_prompt_tokens",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "total_completion_tokens",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "total_tokens",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "total_latency_ms",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "turns_executed",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("correlation_id", sa.String(length=64), nullable=False),
        sa.Column("transcript_summary_json", sa.JSON(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "orchestration_mode IN ('sequential', 'supervisor')",
            name="ck_agent_team_runs_mode_valid",
        ),
        sa.CheckConstraint(
            "status IN ('succeeded', 'failed', 'denied')",
            name="ck_agent_team_runs_status_valid",
        ),
        sa.CheckConstraint(
            "turns_executed >= 0",
            name="ck_agent_team_runs_turns_nonneg",
        ),
        sa.ForeignKeyConstraint(
            ["team_id"],
            ["agent_teams.id"],
            name="fk_agent_team_runs_team_id_agent_teams",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        **_MYSQL_OPTS,
    )
    op.create_index(
        "ix_agent_team_runs_team_id",
        "agent_team_runs",
        ["team_id"],
        unique=False,
    )
    op.create_index(
        "ix_agent_team_runs_correlation_id",
        "agent_team_runs",
        ["correlation_id"],
        unique=False,
    )
    op.create_index(
        "ix_agent_team_runs_created_at",
        "agent_team_runs",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "ix_agent_team_runs_team_created",
        "agent_team_runs",
        ["team_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("agent_team_runs")
    op.drop_table("agent_team_members")
    op.drop_table("agent_teams")
