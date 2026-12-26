"""Live MySQL 8.4 integration tests for SqlAlchemyTeamRepository."""

from uuid import uuid4

import pytest

from agentforge_api.core.config import get_settings
from agentforge_api.core.errors import AppError
from agentforge_api.modules.agents.models import AgentRecord
from agentforge_api.modules.agents.repository import SqlAlchemyAgentRepository
from agentforge_api.modules.teams.models import (
    AgentTeamMemberRecord,
    AgentTeamRecord,
    AgentTeamRunRecord,
)
from agentforge_api.modules.teams.repository import SqlAlchemyTeamRepository


@pytest.mark.mysql_integration
def test_team_repository_roundtrip_and_cascade() -> None:
    settings = get_settings()
    if not settings.mysql_password.get_secret_value().strip():
        pytest.skip("MYSQL_PASSWORD is not configured for mysql_integration test")

    agent_repo = SqlAlchemyAgentRepository(settings)
    team_repo = SqlAlchemyTeamRepository(settings)
    suffix = uuid4().hex[:8]
    a1_slug = f"team-it-lead-{suffix}"
    a2_slug = f"team-it-rev-{suffix}"
    team_slug = f"team-it-{suffix}"

    a1 = AgentRecord(
        slug=a1_slug,
        name="Integration Lead",
        role="Architect",
        provider_slug="demo",
        model_name="demo-local-v1",
        system_prompt="Lead integration check.",
        max_tokens=256,
        max_steps=4,
        timeout_seconds=20,
        permissions_json=["repo:read", "models:generate"],
        version=1,
    )
    a2 = AgentRecord(
        slug=a2_slug,
        name="Integration Reviewer",
        role="Reviewer",
        provider_slug="demo",
        model_name="demo-local-v1",
        system_prompt="Review integration check.",
        max_tokens=256,
        max_steps=4,
        timeout_seconds=20,
        permissions_json=["audit:read", "models:generate"],
        version=1,
    )

    try:
        saved_a1 = agent_repo.create(a1)
        saved_a2 = agent_repo.create(a2)

        assert team_repo.get_agents_by_slugs([]) == {}
        assert team_repo.get_agents_by_ids([]) == {}
        resolved_by_slug = team_repo.get_agents_by_slugs([a1_slug, a2_slug])
        assert set(resolved_by_slug) == {a1_slug, a2_slug}
        resolved_by_id = team_repo.get_agents_by_ids([saved_a1.id, saved_a2.id])
        assert set(resolved_by_id) == {saved_a1.id, saved_a2.id}

        team = AgentTeamRecord(
            slug=team_slug,
            name="Integration Squad",
            description="MySQL 8.4 integration test team",
            orchestration_mode="supervisor",
            max_turns=6,
            max_tokens_per_turn=256,
            timeout_seconds=20,
            version=1,
        )
        members = [
            AgentTeamMemberRecord(
                team_id="",
                agent_id=saved_a1.id,
                team_role="lead",
                step_order=1,
                is_required=True,
            ),
            AgentTeamMemberRecord(
                team_id="",
                agent_id=saved_a2.id,
                team_role="reviewer",
                step_order=2,
                is_required=True,
            ),
        ]
        created = team_repo.create_team(team, members)
        assert any(row.slug == team_slug for row in team_repo.list_teams())
        loaded = team_repo.get_by_slug(team_slug)
        assert loaded is not None
        assert loaded.id == created.id
        loaded_members = team_repo.list_members(created.id)
        assert [m.team_role for m in loaded_members] == ["lead", "reviewer"]

        dup = AgentTeamRecord(
            slug=team_slug,
            name="Duplicate Squad",
            orchestration_mode="sequential",
            max_turns=4,
            max_tokens_per_turn=256,
            timeout_seconds=20,
            version=1,
        )
        with pytest.raises(AppError) as exc_info:
            team_repo.create_team(dup, [])
        assert exc_info.value.status_code == 409

        loaded.name = "Integration Squad Updated"
        loaded.orchestration_mode = "sequential"
        loaded.version = 2
        updated = team_repo.update_team(
            loaded,
            [
                AgentTeamMemberRecord(
                    team_id="",
                    agent_id=saved_a2.id,
                    team_role="reviewer",
                    step_order=1,
                    is_required=True,
                ),
            ],
        )
        assert updated.version == 2
        assert updated.name == "Integration Squad Updated"
        assert len(team_repo.list_members(updated.id)) == 1

        run_record = AgentTeamRunRecord(
            team_id=updated.id,
            orchestration_mode="sequential",
            status="succeeded",
            is_demo=True,
            total_prompt_tokens=20,
            total_completion_tokens=30,
            total_tokens=50,
            total_latency_ms=12,
            turns_executed=1,
            correlation_id=f"it-{suffix}",
            transcript_summary_json={"turns": [{"agent_slug": a2_slug}]},
        )
        assert team_repo.create_run(run_record) is True
        runs = team_repo.list_runs(updated.id, limit=10)
        assert len(runs) == 1
        assert runs[0].total_tokens == 50

        assert team_repo.delete_team(team_slug) is True
        assert team_repo.delete_team(team_slug) is False
        assert team_repo.get_by_slug(team_slug) is None
    finally:
        team_repo.delete_team(team_slug)
        agent_repo.delete(a1_slug)
        agent_repo.delete(a2_slug)
