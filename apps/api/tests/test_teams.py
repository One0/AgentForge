"""Unit, policy, RBAC, and API route tests for Agent Teams."""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.main import create_app
from agentforge_api.modules.agents.models import AgentRecord
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.auth.policy import resolve_required_role
from agentforge_api.modules.providers.service import ModelGatewayService
from agentforge_api.modules.teams.models import (
    AgentTeamMemberRecord,
    AgentTeamRecord,
    AgentTeamRunRecord,
)
from agentforge_api.modules.teams.policy import (
    RosterMemberSpec,
    build_execution_plan,
    truncate_handoff,
    validate_team_configuration,
)
from agentforge_api.modules.teams.router import get_team_service
from agentforge_api.modules.teams.service import TeamService


def _make_agent(slug: str, *, provider_slug: str = "demo", max_tokens: int = 512) -> AgentRecord:
    now = datetime.now(UTC)
    return AgentRecord(
        id=str(uuid4()),
        slug=slug,
        name=slug.replace("-", " ").title(),
        role="Specialist",
        provider_slug=provider_slug,
        model_name="demo-local-v1",
        system_prompt=f"Act as {slug}.",
        max_tokens=max_tokens,
        max_steps=5,
        timeout_seconds=30,
        permissions_json=["repo:read", "models:generate"],
        version=1,
        created_at=now,
        updated_at=now,
    )


class _FakeTeamRepository:
    def __init__(self, agents: Sequence[AgentRecord]) -> None:
        self.agents_by_slug: dict[str, AgentRecord] = {a.slug: a for a in agents}
        self.agents_by_id: dict[str, AgentRecord] = {a.id: a for a in agents}
        self.teams: dict[str, AgentTeamRecord] = {}
        self.members: dict[str, list[AgentTeamMemberRecord]] = {}
        self.runs: dict[str, list[AgentTeamRunRecord]] = {}

    def list_teams(self) -> list[AgentTeamRecord]:
        return list(self.teams.values())

    def get_by_slug(self, slug: str) -> AgentTeamRecord | None:
        return self.teams.get(slug)

    def list_members(self, team_id: str) -> list[AgentTeamMemberRecord]:
        return sorted(self.members.get(team_id, []), key=lambda item: item.step_order)

    def get_agents_by_slugs(self, slugs: Sequence[str]) -> dict[str, AgentRecord]:
        return {slug: self.agents_by_slug[slug] for slug in slugs if slug in self.agents_by_slug}

    def get_agents_by_ids(self, agent_ids: Sequence[str]) -> dict[str, AgentRecord]:
        return {aid: self.agents_by_id[aid] for aid in agent_ids if aid in self.agents_by_id}

    def create_team(
        self,
        team: AgentTeamRecord,
        members: Sequence[AgentTeamMemberRecord],
    ) -> AgentTeamRecord:
        now = datetime.now(UTC)
        team.id = team.id or str(uuid4())
        team.created_at = now
        team.updated_at = now
        self.teams[team.slug] = team
        stored: list[AgentTeamMemberRecord] = []
        for member in members:
            member.id = member.id or str(uuid4())
            member.team_id = team.id
            member.created_at = now
            stored.append(member)
        self.members[team.id] = stored
        self.runs.setdefault(team.id, [])
        return team

    def update_team(
        self,
        team: AgentTeamRecord,
        members: Sequence[AgentTeamMemberRecord] | None = None,
    ) -> AgentTeamRecord:
        team.updated_at = datetime.now(UTC)
        self.teams[team.slug] = team
        if members is not None:
            now = datetime.now(UTC)
            stored: list[AgentTeamMemberRecord] = []
            for member in members:
                member.id = member.id or str(uuid4())
                member.team_id = team.id
                member.created_at = now
                stored.append(member)
            self.members[team.id] = stored
        return team

    def delete_team(self, slug: str) -> bool:
        team = self.teams.pop(slug, None)
        if team is None:
            return False
        self.members.pop(team.id, None)
        self.runs.pop(team.id, None)
        return True

    def create_run(self, record: AgentTeamRunRecord) -> bool:
        record.id = record.id or str(uuid4())
        record.created_at = datetime.now(UTC)
        self.runs.setdefault(record.team_id, []).insert(0, record)
        return True

    def list_runs(self, team_id: str, limit: int) -> list[AgentTeamRunRecord]:
        return self.runs.get(team_id, [])[:limit]


def _make_client(
    *,
    allow_cloud_egress: bool = False,
    agents: Sequence[AgentRecord] | None = None,
) -> tuple[TestClient, _FakeTeamRepository, list[AuditLogRecord]]:
    settings = Settings(
        agentforge_env="test",
        agentforge_demo_mode=True,
        agentforge_allow_cloud_egress=allow_cloud_egress,
    )
    app = create_app(settings)
    repo = _FakeTeamRepository(
        agents
        if agents is not None
        else [
            _make_agent("lead-architect"),
            _make_agent("pr-security-auditor"),
            _make_agent("qa-test-strategist"),
        ]
    )
    audits: list[AuditLogRecord] = []

    def _audit_writer(record: AuditLogRecord) -> bool:
        audits.append(record)
        return True

    service = TeamService(
        settings,
        repository=repo,
        gateway=ModelGatewayService(settings),
        audit_writer=_audit_writer,
    )
    app.dependency_overrides[get_team_service] = lambda: service
    return TestClient(app), repo, audits


def test_team_policy_validation_and_supervisor_plan() -> None:
    specs = [
        RosterMemberSpec(agent_slug="qa-agent", team_role="verifier", step_order=2),
        RosterMemberSpec(agent_slug="lead-agent", team_role="lead", step_order=1),
        RosterMemberSpec(agent_slug="sec-agent", team_role="reviewer", step_order=3),
    ]
    plan = build_execution_plan(orchestration_mode="supervisor", max_turns=6, members=specs)
    assert [(t.turn_index, t.stage, t.agent_slug) for t in plan] == [
        (1, "plan", "lead-agent"),
        (2, "specialist", "qa-agent"),
        (3, "specialist", "sec-agent"),
        (4, "synthesis", "lead-agent"),
    ]

    seq_plan = build_execution_plan(orchestration_mode="sequential", max_turns=3, members=specs)
    assert [(t.turn_index, t.stage, t.agent_slug) for t in seq_plan] == [
        (1, "sequential", "lead-agent"),
        (2, "sequential", "qa-agent"),
        (3, "sequential", "sec-agent"),
    ]

    with pytest.raises(AppError, match="exactly one member"):
        validate_team_configuration(
            orchestration_mode="supervisor",
            max_turns=6,
            members=[RosterMemberSpec(agent_slug="sec-agent", team_role="reviewer", step_order=1)],
        )

    with pytest.raises(AppError, match="at least one non-lead"):
        validate_team_configuration(
            orchestration_mode="supervisor",
            max_turns=6,
            members=[RosterMemberSpec(agent_slug="lead-agent", team_role="lead", step_order=1)],
        )

    with pytest.raises(AppError, match="Duplicate agent"):
        validate_team_configuration(
            orchestration_mode="sequential",
            max_turns=6,
            members=[
                RosterMemberSpec(agent_slug="dup-agent", team_role="specialist", step_order=1),
                RosterMemberSpec(agent_slug="dup-agent", team_role="reviewer", step_order=2),
            ],
        )

    with pytest.raises(AppError, match="Duplicate step_order"):
        validate_team_configuration(
            orchestration_mode="sequential",
            max_turns=6,
            members=[
                RosterMemberSpec(agent_slug="a-one", team_role="specialist", step_order=1),
                RosterMemberSpec(agent_slug="a-two", team_role="reviewer", step_order=1),
            ],
        )

    with pytest.raises(AppError, match="too low"):
        validate_team_configuration(
            orchestration_mode="supervisor",
            max_turns=3,
            members=specs,
        )

    assert truncate_handoff("short") == "short"
    assert truncate_handoff("x" * 20, limit=10) == "xxxxxxxxxx...[truncated]"


def test_rbac_policy_covers_teams_routes() -> None:
    assert resolve_required_role("GET", "/api/v1/teams") == "viewer"
    assert resolve_required_role("GET", "/api/v1/teams/pr-squad") == "viewer"
    assert resolve_required_role("GET", "/api/v1/teams/pr-squad/runs") == "viewer"
    assert resolve_required_role("POST", "/api/v1/teams/pr-squad/run") == "operator"
    assert resolve_required_role("POST", "/api/v1/teams") == "admin"
    assert resolve_required_role("PATCH", "/api/v1/teams/pr-squad") == "admin"
    assert resolve_required_role("DELETE", "/api/v1/teams/pr-squad") == "admin"


def test_team_crud_supervisor_run_redaction_and_delete() -> None:
    client, repo, audits = _make_client()

    create_resp = client.post(
        "/api/v1/teams",
        json={
            "slug": "pr-review-squad",
            "name": "PR Review Squad",
            "description": "Supervisor review squad with security and QA.",
            "orchestration_mode": "supervisor",
            "max_turns": 6,
            "max_tokens_per_turn": 256,
            "timeout_seconds": 30,
            "members": [
                {"agent_slug": "lead-architect", "team_role": "lead", "step_order": 1},
                {"agent_slug": "pr-security-auditor", "team_role": "reviewer", "step_order": 2},
                {"agent_slug": "qa-test-strategist", "team_role": "verifier", "step_order": 3},
            ],
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["slug"] == "pr-review-squad"
    assert created["version"] == 1
    assert len(created["members"]) == 3

    dup_resp = client.post(
        "/api/v1/teams",
        json={
            "slug": "pr-review-squad",
            "name": "Duplicate Squad",
            "orchestration_mode": "sequential",
            "members": [
                {"agent_slug": "lead-architect", "team_role": "lead", "step_order": 1},
            ],
        },
    )
    assert dup_resp.status_code == 409

    list_resp = client.get("/api/v1/teams")
    assert list_resp.status_code == 200
    assert len(list_resp.json()["teams"]) == 1
    assert list_resp.json()["allowed_modes"] == ["sequential", "supervisor"]

    secret_marker = "sk-test-SUPERSECRET-9988776655"
    run_resp = client.post(
        "/api/v1/teams/pr-review-squad/run",
        json={"task_prompt": f"Review cookie flags {secret_marker}", "temperature": 0.1},
    )
    assert run_resp.status_code == 200
    run_data = run_resp.json()
    assert run_data["status"] == "succeeded"
    assert run_data["is_demo"] is True
    assert run_data["turns_executed"] == 4
    assert [t["stage"] for t in run_data["turns"]] == [
        "plan",
        "specialist",
        "specialist",
        "synthesis",
    ]
    assert run_data["run_persisted"] is True
    assert run_data["audit_persisted"] is True

    runs_resp = client.get("/api/v1/teams/pr-review-squad/runs")
    assert runs_resp.status_code == 200
    persisted_runs = runs_resp.json()["runs"]
    assert len(persisted_runs) == 1
    assert secret_marker not in str(persisted_runs[0]["transcript_summary_json"])
    assert persisted_runs[0]["turns_executed"] == 4
    assert len(repo.runs[created["id"]]) == 1

    patch_bad = client.patch(
        "/api/v1/teams/pr-review-squad",
        json={"max_turns": 2},
    )
    assert patch_bad.status_code == 400

    patch_ok = client.patch(
        "/api/v1/teams/pr-review-squad",
        json={"name": "PR Review Squad v2", "orchestration_mode": "sequential"},
    )
    assert patch_ok.status_code == 200
    assert patch_ok.json()["version"] == 2
    assert patch_ok.json()["orchestration_mode"] == "sequential"

    delete_resp = client.delete("/api/v1/teams/pr-review-squad")
    assert delete_resp.status_code == 200
    assert delete_resp.json()["deleted"] is True
    assert client.get("/api/v1/teams/pr-review-squad").status_code == 404
    assert client.delete("/api/v1/teams/pr-review-squad").status_code == 404
    assert any(event.event_type == "team.run" and event.outcome == "ok" for event in audits)


def test_team_run_fails_closed_on_cloud_egress_denied() -> None:
    client, repo, audits = _make_client(
        allow_cloud_egress=False,
        agents=[
            _make_agent("demo-lead", provider_slug="demo"),
            _make_agent("cloud-reviewer", provider_slug="openai"),
        ],
    )
    create_resp = client.post(
        "/api/v1/teams",
        json={
            "slug": "hybrid-squad",
            "name": "Hybrid Squad",
            "orchestration_mode": "sequential",
            "members": [
                {"agent_slug": "demo-lead", "team_role": "lead", "step_order": 1},
                {"agent_slug": "cloud-reviewer", "team_role": "reviewer", "step_order": 2},
            ],
        },
    )
    assert create_resp.status_code == 201
    team_id = create_resp.json()["id"]

    run_resp = client.post(
        "/api/v1/teams/hybrid-squad/run",
        json={"task_prompt": "Inspect auth middleware."},
    )
    assert run_resp.status_code == 403
    assert run_resp.json()["error"]["code"] == "cloud_egress_denied"
    assert len(repo.runs[team_id]) == 1
    assert repo.runs[team_id][0].status == "denied"
    assert repo.runs[team_id][0].turns_executed == 1
    assert any(event.event_type == "team.run" and event.outcome == "denied" for event in audits)


def test_team_create_rejects_unknown_agent() -> None:
    client, _, _ = _make_client()
    resp = client.post(
        "/api/v1/teams",
        json={
            "slug": "broken-squad",
            "name": "Broken Squad",
            "orchestration_mode": "sequential",
            "members": [
                {"agent_slug": "does-not-exist", "team_role": "specialist", "step_order": 1},
            ],
        },
    )
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "agent_not_found"
