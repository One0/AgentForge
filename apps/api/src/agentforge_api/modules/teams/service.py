"""Agent Teams service coordinating rosters, policies, orchestration runs, and audit."""

import logging
from collections.abc import Callable, Mapping, Sequence
from typing import Any, cast

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.core.logging import correlation_id_var
from agentforge_api.core.redaction import redact_mapping
from agentforge_api.modules.agents.models import AgentRecord
from agentforge_api.modules.audit.models import AuditLogRecord, build_audit_log
from agentforge_api.modules.providers.schemas import GenerateRequest
from agentforge_api.modules.providers.service import ModelGatewayService, persist_audit_log
from agentforge_api.modules.teams.models import (
    AgentTeamMemberRecord,
    AgentTeamRecord,
    AgentTeamRunRecord,
)
from agentforge_api.modules.teams.policy import (
    MAX_TEAM_MEMBERS,
    ORCHESTRATION_MODES,
    TEAM_ROLES,
    OrchestrationMode,
    PlannedTurn,
    RosterMemberSpec,
    TeamRole,
    build_execution_plan,
    truncate_handoff,
    validate_team_configuration,
)
from agentforge_api.modules.teams.repository import SqlAlchemyTeamRepository, TeamRepository
from agentforge_api.modules.teams.schemas import (
    TeamCreateRequest,
    TeamDeleteResponse,
    TeamListResponse,
    TeamMemberInput,
    TeamMemberResponse,
    TeamResponse,
    TeamRunListResponse,
    TeamRunRecordResponse,
    TeamRunRequest,
    TeamRunResponse,
    TeamTurnResponse,
    TeamUpdateRequest,
)

logger = logging.getLogger("agentforge_api.teams")

AuditWriter = Callable[[AuditLogRecord], bool]

_DENIED_ERROR_CODES: frozenset[str] = frozenset(
    {
        "cloud_egress_denied",
        "outbound_secret_detected",
        "cloud_budget_exceeded",
        "daily_token_limit_exceeded",
        "request_budget_exceeded",
    }
)


def _build_turn_prompt(
    *,
    task_prompt: str,
    planned: PlannedTurn,
    roster: Sequence[RosterMemberSpec],
    prior_turns: Sequence[TeamTurnResponse],
) -> str:
    if planned.stage == "plan":
        specialists = ", ".join(
            f"{item.agent_slug} ({item.team_role})" for item in roster if item.team_role != "lead"
        )
        return (
            f"Team Task:\n{task_prompt}\n\n"
            f"Role: Lead Coordinator (planning stage).\n"
            f"Assigned specialists: {specialists}.\n"
            "Produce a concise execution brief and checklist for the team."
        )

    if planned.stage == "synthesis":
        notes = "\n\n".join(
            f"[{turn.turn_index} | {turn.stage} | {turn.agent_slug} ({turn.team_role})]\n"
            f"{truncate_handoff(turn.content)}"
            for turn in prior_turns
        )
        return (
            f"Team Task:\n{task_prompt}\n\n"
            f"Role: Lead Coordinator (synthesis stage).\n"
            f"Prior Team Contributions:\n{notes}\n\n"
            "Synthesize the team's findings into one clear, actionable recommendation."
        )

    if not prior_turns:
        return (
            f"Team Task:\n{task_prompt}\n\nRole: {planned.team_role} (turn {planned.turn_index})."
        )

    notes = "\n\n".join(
        f"[{turn.turn_index} | {turn.stage} | {turn.agent_slug} ({turn.team_role})]\n"
        f"{truncate_handoff(turn.content)}"
        for turn in prior_turns
    )
    return (
        f"Team Task:\n{task_prompt}\n\n"
        f"Role: {planned.team_role} (turn {planned.turn_index}).\n"
        f"Prior Handoff Context:\n{notes}\n\n"
        "Contribute from your role without repeating prior points unnecessarily."
    )


def _to_run_record_response(record: AgentTeamRunRecord) -> TeamRunRecordResponse:
    return TeamRunRecordResponse(
        id=record.id,
        team_id=record.team_id,
        orchestration_mode=cast(OrchestrationMode, record.orchestration_mode),
        status=record.status,
        is_demo=record.is_demo,
        total_prompt_tokens=record.total_prompt_tokens,
        total_completion_tokens=record.total_completion_tokens,
        total_tokens=record.total_tokens,
        total_latency_ms=record.total_latency_ms,
        turns_executed=record.turns_executed,
        correlation_id=record.correlation_id,
        transcript_summary_json=record.transcript_summary_json,
        created_at=record.created_at,
    )


class TeamService:
    """Orchestrates Agent Teams CRUD, role policies, and bounded multi-agent runs."""

    def __init__(
        self,
        settings: Settings,
        *,
        repository: TeamRepository | None = None,
        gateway: ModelGatewayService | None = None,
        audit_writer: AuditWriter | None = None,
    ) -> None:
        self._settings = settings
        self._repository: TeamRepository = repository or SqlAlchemyTeamRepository(settings)
        self._gateway: ModelGatewayService = gateway or ModelGatewayService(settings)
        self._audit_writer: AuditWriter = audit_writer or (
            lambda record: persist_audit_log(self._settings, record)
        )

    def _record_audit(
        self,
        *,
        event_type: str,
        resource_id: str,
        outcome: str,
        details: Mapping[str, Any],
    ) -> bool:
        record = build_audit_log(
            event_type=event_type,
            actor_type="user",
            actor_id="local-owner",
            resource_type="team",
            resource_id=resource_id,
            outcome=outcome,
            correlation_id=correlation_id_var.get(),
            details=details,
        )
        logger.info(
            "Agent Teams audit event",
            extra={
                "extra_fields": {
                    "event_type": event_type,
                    "team_slug": resource_id,
                    "outcome": outcome,
                    **(record.details_json or {}),
                }
            },
        )
        return self._audit_writer(record)

    def _require_team(self, slug: str) -> AgentTeamRecord:
        normalized = slug.strip().lower()
        team = self._repository.get_by_slug(normalized)
        if team is None:
            raise AppError(
                code="team_not_found",
                status_code=404,
                message=f"Agent team '{slug}' was not found.",
            )
        return team

    def _resolve_member_inputs(
        self,
        *,
        orchestration_mode: str,
        max_turns: int,
        inputs: Sequence[TeamMemberInput],
    ) -> tuple[list[RosterMemberSpec], list[AgentTeamMemberRecord]]:
        specs = [
            RosterMemberSpec(
                agent_slug=item.agent_slug.strip().lower(),
                team_role=item.team_role,
                step_order=item.step_order,
                is_required=item.is_required,
            )
            for item in inputs
        ]
        ordered = validate_team_configuration(
            orchestration_mode=orchestration_mode,
            max_turns=max_turns,
            members=specs,
        )
        agents_by_slug = self._repository.get_agents_by_slugs([item.agent_slug for item in ordered])
        missing = [item.agent_slug for item in ordered if item.agent_slug not in agents_by_slug]
        if missing:
            raise AppError(
                code="agent_not_found",
                status_code=404,
                message=f"Unknown agent slug(s) for team roster: {', '.join(missing)}.",
            )
        records = [
            AgentTeamMemberRecord(
                team_id="",
                agent_id=agents_by_slug[item.agent_slug].id,
                team_role=item.team_role,
                step_order=item.step_order,
                is_required=item.is_required,
            )
            for item in ordered
        ]
        return ordered, records

    def _hydrate_team(self, team: AgentTeamRecord) -> TeamResponse:
        members = self._repository.list_members(team.id)
        agents_by_id = self._repository.get_agents_by_ids([member.agent_id for member in members])
        hydrated_members: list[TeamMemberResponse] = []
        for member in members:
            agent = agents_by_id.get(member.agent_id)
            if agent is None:
                continue
            hydrated_members.append(
                TeamMemberResponse(
                    id=member.id,
                    agent_id=member.agent_id,
                    agent_slug=agent.slug,
                    agent_name=agent.name,
                    agent_role=agent.role,
                    provider_slug=agent.provider_slug,
                    model_name=agent.model_name,
                    team_role=cast(TeamRole, member.team_role),
                    step_order=member.step_order,
                    is_required=member.is_required,
                )
            )
        return TeamResponse(
            id=team.id,
            slug=team.slug,
            name=team.name,
            description=team.description,
            orchestration_mode=cast(OrchestrationMode, team.orchestration_mode),
            max_turns=team.max_turns,
            max_tokens_per_turn=team.max_tokens_per_turn,
            timeout_seconds=team.timeout_seconds,
            version=team.version,
            members=hydrated_members,
            created_at=team.created_at,
            updated_at=team.updated_at,
        )

    def list_teams(self) -> TeamListResponse:
        teams = [self._hydrate_team(team) for team in self._repository.list_teams()]
        return TeamListResponse(
            teams=teams,
            allowed_modes=list(ORCHESTRATION_MODES),
            allowed_roles=list(TEAM_ROLES),
            max_members=MAX_TEAM_MEMBERS,
            correlation_id=correlation_id_var.get(),
        )

    def get_team(self, slug: str) -> TeamResponse:
        return self._hydrate_team(self._require_team(slug))

    def create_team(self, payload: TeamCreateRequest) -> TeamResponse:
        slug = payload.slug.strip().lower()
        if self._repository.get_by_slug(slug) is not None:
            raise AppError(
                code="team_conflict",
                status_code=409,
                message=f"Agent team '{slug}' already exists.",
            )
        ordered, member_records = self._resolve_member_inputs(
            orchestration_mode=payload.orchestration_mode,
            max_turns=payload.max_turns,
            inputs=payload.members,
        )
        description = payload.description.strip() if payload.description else None
        team_record = AgentTeamRecord(
            slug=slug,
            name=payload.name.strip(),
            description=description or None,
            orchestration_mode=payload.orchestration_mode,
            max_turns=payload.max_turns,
            max_tokens_per_turn=payload.max_tokens_per_turn,
            timeout_seconds=payload.timeout_seconds,
            version=1,
        )
        saved = self._repository.create_team(team_record, member_records)
        self._record_audit(
            event_type="team.created",
            resource_id=saved.slug,
            outcome="ok",
            details={
                "orchestration_mode": saved.orchestration_mode,
                "member_count": len(ordered),
                "max_turns": saved.max_turns,
            },
        )
        return self._hydrate_team(saved)

    def update_team(self, slug: str, payload: TeamUpdateRequest) -> TeamResponse:
        team = self._require_team(slug)
        target_mode = (
            payload.orchestration_mode
            if payload.orchestration_mode is not None
            else team.orchestration_mode
        )
        target_max_turns = payload.max_turns if payload.max_turns is not None else team.max_turns

        new_member_records: list[AgentTeamMemberRecord] | None = None
        if payload.members is not None:
            _, new_member_records = self._resolve_member_inputs(
                orchestration_mode=target_mode,
                max_turns=target_max_turns,
                inputs=payload.members,
            )
            member_count = len(new_member_records)
        else:
            existing_members = self._repository.list_members(team.id)
            agents_by_id = self._repository.get_agents_by_ids(
                [item.agent_id for item in existing_members]
            )
            existing_specs = [
                RosterMemberSpec(
                    agent_slug=agents_by_id[item.agent_id].slug,
                    team_role=cast(TeamRole, item.team_role),
                    step_order=item.step_order,
                    is_required=item.is_required,
                )
                for item in existing_members
                if item.agent_id in agents_by_id
            ]
            validate_team_configuration(
                orchestration_mode=target_mode,
                max_turns=target_max_turns,
                members=existing_specs,
            )
            member_count = len(existing_specs)

        if payload.name is not None:
            team.name = payload.name.strip()
        if payload.description is not None:
            team.description = payload.description.strip() or None
        team.orchestration_mode = target_mode
        team.max_turns = target_max_turns
        if payload.max_tokens_per_turn is not None:
            team.max_tokens_per_turn = payload.max_tokens_per_turn
        if payload.timeout_seconds is not None:
            team.timeout_seconds = payload.timeout_seconds
        team.version += 1

        saved = self._repository.update_team(team, new_member_records)
        self._record_audit(
            event_type="team.updated",
            resource_id=saved.slug,
            outcome="ok",
            details={
                "orchestration_mode": saved.orchestration_mode,
                "member_count": member_count,
                "version": saved.version,
            },
        )
        return self._hydrate_team(saved)

    def delete_team(self, slug: str) -> TeamDeleteResponse:
        normalized = slug.strip().lower()
        deleted = self._repository.delete_team(normalized)
        if not deleted:
            raise AppError(
                code="team_not_found",
                status_code=404,
                message=f"Agent team '{slug}' was not found.",
            )
        audit_persisted = self._record_audit(
            event_type="team.deleted",
            resource_id=normalized,
            outcome="ok",
            details={"deleted": True},
        )
        return TeamDeleteResponse(
            slug=normalized,
            deleted=True,
            audit_persisted=audit_persisted,
            correlation_id=correlation_id_var.get(),
        )

    def list_runs(self, slug: str, *, limit: int = 20) -> TeamRunListResponse:
        team = self._require_team(slug)
        runs = [_to_run_record_response(row) for row in self._repository.list_runs(team.id, limit)]
        return TeamRunListResponse(
            team_slug=team.slug,
            runs=runs,
            correlation_id=correlation_id_var.get(),
        )

    async def run_team(self, slug: str, payload: TeamRunRequest) -> TeamRunResponse:
        team = self._require_team(slug)
        members = self._repository.list_members(team.id)
        agents_by_id = self._repository.get_agents_by_ids([member.agent_id for member in members])
        agents_by_slug: dict[str, AgentRecord] = {}
        roster: list[RosterMemberSpec] = []
        for member in members:
            agent = agents_by_id.get(member.agent_id)
            if agent is None:
                continue
            agents_by_slug[agent.slug] = agent
            roster.append(
                RosterMemberSpec(
                    agent_slug=agent.slug,
                    team_role=cast(TeamRole, member.team_role),
                    step_order=member.step_order,
                    is_required=member.is_required,
                )
            )

        mode = cast(OrchestrationMode, team.orchestration_mode)
        plan = build_execution_plan(
            orchestration_mode=mode,
            max_turns=team.max_turns,
            members=roster,
        )

        corr_id = correlation_id_var.get()
        task_prompt = payload.task_prompt.strip()
        completed_turns: list[TeamTurnResponse] = []
        turn_summaries: list[dict[str, Any]] = []
        total_prompt = 0
        total_completion = 0
        total_tokens = 0
        total_latency = 0

        for planned in plan:
            agent = agents_by_slug[planned.agent_slug]
            requested_max = (
                payload.max_tokens_per_turn
                if payload.max_tokens_per_turn is not None
                else team.max_tokens_per_turn
            )
            effective_max_tokens = min(requested_max, team.max_tokens_per_turn, agent.max_tokens)
            effective_timeout = float(min(team.timeout_seconds, agent.timeout_seconds))
            turn_prompt = _build_turn_prompt(
                task_prompt=task_prompt,
                planned=planned,
                roster=roster,
                prior_turns=completed_turns,
            )

            gen_request = GenerateRequest(
                provider_slug=agent.provider_slug,
                model=agent.model_name,
                prompt=turn_prompt,
                system_prompt=agent.system_prompt,
                max_tokens=effective_max_tokens,
                temperature=payload.temperature,
                timeout_seconds=effective_timeout,
            )

            try:
                result = await self._gateway.generate(gen_request)
            except AppError as exc:
                status_label = "denied" if exc.code in _DENIED_ERROR_CODES else "failed"
                raw_rules = exc.details.get("matched_rules") if exc.details else None
                summary_payload: dict[str, Any] = {
                    "error_code": exc.code,
                    "failed_turn_index": planned.turn_index,
                    "failed_agent_slug": agent.slug,
                    "completed_turns": turn_summaries,
                }
                audit_details: dict[str, Any] = {
                    "orchestration_mode": mode,
                    "error_code": exc.code,
                    "failed_turn_index": planned.turn_index,
                    "failed_agent_slug": agent.slug,
                    "turns_executed": len(completed_turns),
                }
                if isinstance(raw_rules, list) and raw_rules:
                    summary_payload["matched_rules"] = list(raw_rules)
                    audit_details["matched_rules"] = list(raw_rules)

                is_demo = (
                    all(turn.is_demo for turn in completed_turns)
                    if completed_turns
                    else (agent.provider_slug == "demo")
                )
                failed_record = AgentTeamRunRecord(
                    team_id=team.id,
                    orchestration_mode=mode,
                    status=status_label,
                    is_demo=is_demo,
                    total_prompt_tokens=total_prompt,
                    total_completion_tokens=total_completion,
                    total_tokens=total_tokens,
                    total_latency_ms=total_latency,
                    turns_executed=len(completed_turns),
                    correlation_id=corr_id,
                    transcript_summary_json=redact_mapping(summary_payload),
                )
                self._repository.create_run(failed_record)
                self._record_audit(
                    event_type="team.run",
                    resource_id=team.slug,
                    outcome=status_label,
                    details=audit_details,
                )
                raise

            turn_resp = TeamTurnResponse(
                turn_index=planned.turn_index,
                stage=planned.stage,
                agent_slug=agent.slug,
                team_role=planned.team_role,
                provider_slug=result.provider_slug,
                provider_type=result.provider_type,
                model=result.model,
                is_demo=result.is_demo,
                content=result.content,
                prompt_tokens=result.usage.prompt_tokens,
                completion_tokens=result.usage.completion_tokens,
                total_tokens=result.usage.total_tokens,
                latency_ms=result.latency_ms,
                finish_reason=result.finish_reason,
                effective_max_tokens=effective_max_tokens,
            )
            completed_turns.append(turn_resp)
            total_prompt += result.usage.prompt_tokens
            total_completion += result.usage.completion_tokens
            total_tokens += result.usage.total_tokens
            total_latency += result.latency_ms
            turn_summaries.append(
                {
                    "turn_index": planned.turn_index,
                    "stage": planned.stage,
                    "agent_slug": agent.slug,
                    "team_role": planned.team_role,
                    "provider_slug": result.provider_slug,
                    "model": result.model,
                    "is_demo": result.is_demo,
                    "total_tokens": result.usage.total_tokens,
                    "latency_ms": result.latency_ms,
                    "finish_reason": result.finish_reason,
                    "content_chars": len(result.content),
                }
            )

        all_demo = all(turn.is_demo for turn in completed_turns)
        run_record = AgentTeamRunRecord(
            team_id=team.id,
            orchestration_mode=mode,
            status="succeeded",
            is_demo=all_demo,
            total_prompt_tokens=total_prompt,
            total_completion_tokens=total_completion,
            total_tokens=total_tokens,
            total_latency_ms=total_latency,
            turns_executed=len(completed_turns),
            correlation_id=corr_id,
            transcript_summary_json=redact_mapping(
                {
                    "orchestration_mode": mode,
                    "turns": turn_summaries,
                }
            ),
        )
        run_persisted = self._repository.create_run(run_record)
        audit_persisted = self._record_audit(
            event_type="team.run",
            resource_id=team.slug,
            outcome="ok",
            details={
                "orchestration_mode": mode,
                "is_demo": all_demo,
                "turns_executed": len(completed_turns),
                "total_tokens": total_tokens,
                "total_latency_ms": total_latency,
            },
        )
        return TeamRunResponse(
            team_slug=team.slug,
            orchestration_mode=mode,
            status="succeeded",
            is_demo=all_demo,
            turns_executed=len(completed_turns),
            total_prompt_tokens=total_prompt,
            total_completion_tokens=total_completion,
            total_tokens=total_tokens,
            total_latency_ms=total_latency,
            turns=completed_turns,
            run_persisted=run_persisted,
            audit_persisted=audit_persisted,
            correlation_id=corr_id,
        )
