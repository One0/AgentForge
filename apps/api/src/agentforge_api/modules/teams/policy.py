"""Orchestration policies and turn planning for Agent Teams."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from agentforge_api.core.errors import AppError

OrchestrationMode = Literal["sequential", "supervisor"]
TeamRole = Literal["lead", "reviewer", "specialist", "verifier"]
TurnStage = Literal["sequential", "plan", "specialist", "synthesis"]

ORCHESTRATION_MODES: tuple[OrchestrationMode, ...] = ("sequential", "supervisor")
TEAM_ROLES: tuple[TeamRole, ...] = ("lead", "reviewer", "specialist", "verifier")
MAX_TEAM_MEMBERS = 8
MAX_HANDOFF_CHARS = 1_200


@dataclass(frozen=True, slots=True)
class RosterMemberSpec:
    """Normalized member entry used by validation and execution planning."""

    agent_slug: str
    team_role: TeamRole
    step_order: int
    is_required: bool = True


@dataclass(frozen=True, slots=True)
class PlannedTurn:
    """Single bounded turn in a team orchestration run."""

    turn_index: int
    stage: TurnStage
    agent_slug: str
    team_role: TeamRole


def validate_team_configuration(
    *,
    orchestration_mode: str,
    max_turns: int,
    members: Sequence[RosterMemberSpec],
) -> list[RosterMemberSpec]:
    """Validate team orchestration rules and return members sorted by step_order."""
    if orchestration_mode not in ORCHESTRATION_MODES:
        raise AppError(
            code="invalid_team_configuration",
            status_code=400,
            message=f"Unsupported orchestration_mode '{orchestration_mode}'.",
        )
    if not members:
        raise AppError(
            code="invalid_team_configuration",
            status_code=400,
            message="An agent team must include at least one member.",
        )
    if len(members) > MAX_TEAM_MEMBERS:
        raise AppError(
            code="invalid_team_configuration",
            status_code=400,
            message=f"An agent team can include at most {MAX_TEAM_MEMBERS} members.",
        )

    seen_slugs: set[str] = set()
    seen_orders: set[int] = set()
    for member in members:
        if member.team_role not in TEAM_ROLES:
            raise AppError(
                code="invalid_team_configuration",
                status_code=400,
                message=f"Unsupported team_role '{member.team_role}'.",
            )
        if member.agent_slug in seen_slugs:
            raise AppError(
                code="invalid_team_configuration",
                status_code=400,
                message=f"Duplicate agent '{member.agent_slug}' in team roster.",
            )
        if member.step_order in seen_orders:
            raise AppError(
                code="invalid_team_configuration",
                status_code=400,
                message=f"Duplicate step_order '{member.step_order}' in team roster.",
            )
        seen_slugs.add(member.agent_slug)
        seen_orders.add(member.step_order)

    ordered = sorted(members, key=lambda item: item.step_order)

    if orchestration_mode == "supervisor":
        leads = [item for item in ordered if item.team_role == "lead"]
        specialists = [item for item in ordered if item.team_role != "lead"]
        if len(leads) != 1:
            raise AppError(
                code="invalid_team_configuration",
                status_code=400,
                message="Supervisor mode requires exactly one member with team_role 'lead'.",
            )
        if not specialists:
            raise AppError(
                code="invalid_team_configuration",
                status_code=400,
                message="Supervisor mode requires at least one non-lead specialist member.",
            )
        required_turns = len(ordered) + 1
    else:
        required_turns = len(ordered)

    if required_turns > max_turns:
        raise AppError(
            code="invalid_team_configuration",
            status_code=400,
            message=(
                f"Configured max_turns ({max_turns}) is too low for "
                f"{orchestration_mode} mode (requires {required_turns} turns)."
            ),
        )

    return ordered


def build_execution_plan(
    *,
    orchestration_mode: OrchestrationMode,
    max_turns: int,
    members: Sequence[RosterMemberSpec],
) -> list[PlannedTurn]:
    """Produce the deterministic turn-by-turn plan for sequential or supervisor runs."""
    ordered = validate_team_configuration(
        orchestration_mode=orchestration_mode,
        max_turns=max_turns,
        members=members,
    )
    if orchestration_mode == "sequential":
        return [
            PlannedTurn(
                turn_index=index,
                stage="sequential",
                agent_slug=member.agent_slug,
                team_role=member.team_role,
            )
            for index, member in enumerate(ordered, start=1)
        ]

    lead = next(member for member in ordered if member.team_role == "lead")
    specialists = [member for member in ordered if member.team_role != "lead"]
    plan: list[PlannedTurn] = [
        PlannedTurn(
            turn_index=1,
            stage="plan",
            agent_slug=lead.agent_slug,
            team_role=lead.team_role,
        )
    ]
    for offset, member in enumerate(specialists, start=2):
        plan.append(
            PlannedTurn(
                turn_index=offset,
                stage="specialist",
                agent_slug=member.agent_slug,
                team_role=member.team_role,
            )
        )
    plan.append(
        PlannedTurn(
            turn_index=len(plan) + 1,
            stage="synthesis",
            agent_slug=lead.agent_slug,
            team_role=lead.team_role,
        )
    )
    return plan


def truncate_handoff(text: str, *, limit: int = MAX_HANDOFF_CHARS) -> str:
    """Bound handoff context passed between turns in memory."""
    cleaned = text.strip()
    if len(cleaned) <= limit:
        return cleaned
    return f"{cleaned[:limit]}...[truncated]"
