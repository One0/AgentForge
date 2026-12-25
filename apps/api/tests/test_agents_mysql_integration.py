"""MySQL 8.4 integration tests for SqlAlchemyAgentRepository."""

from collections.abc import Generator
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import text

from agentforge_api.core.config import get_settings
from agentforge_api.core.database import get_db_session, reset_engine
from agentforge_api.core.errors import AppError
from agentforge_api.modules.agents.models import AgentRecord, AgentRunRecord
from agentforge_api.modules.agents.repository import SqlAlchemyAgentRepository


@pytest.fixture
def mysql_repo() -> Generator[SqlAlchemyAgentRepository]:
    """Provide a repository bound to live MySQL 8.4 with clean engine disposal."""
    settings = get_settings()
    if not settings.mysql_password.get_secret_value().strip():
        pytest.fail("MYSQL_PASSWORD is not configured; cannot run mysql_integration tests.")
    reset_engine()
    try:
        yield SqlAlchemyAgentRepository(settings)
    finally:
        reset_engine()


def _make_agent(slug: str, name: str, created_at: datetime) -> AgentRecord:
    return AgentRecord(
        slug=slug,
        name=name,
        role="reviewer",
        provider_slug="demo",
        provider_id=None,
        model_name="demo/deterministic-v1",
        system_prompt="Verify repository persistence.",
        max_tokens=256,
        max_steps=4,
        timeout_seconds=20,
        permissions_json=["repo:read", "models:generate"],
        version=1,
        created_at=created_at,
        updated_at=created_at,
    )


@pytest.mark.mysql_integration
def test_agent_repository_crud_conflicts_runs_and_cascade(
    mysql_repo: SqlAlchemyAgentRepository,
) -> None:
    suffix = uuid4().hex[:8]
    slug_a = f"it-agent-a-{suffix}"
    slug_b = f"it-agent-b-{suffix}"
    missing_slug = f"it-missing-{suffix}"
    created_slugs: list[str] = []

    try:
        assert mysql_repo.get_by_slug(missing_slug) is None
        assert mysql_repo.delete(missing_slug) is False

        t1 = datetime(2026, 12, 25, 10, 0, 0, tzinfo=UTC)
        t2 = datetime(2026, 12, 25, 10, 0, 10, tzinfo=UTC)

        agent_a = mysql_repo.create(_make_agent(slug_a, "Integration Agent A", t1))
        created_slugs.append(slug_a)
        assert agent_a.id
        assert agent_a.version == 1
        assert agent_a.permissions_json == ["repo:read", "models:generate"]

        mysql_repo.create(_make_agent(slug_b, "Integration Agent B", t2))
        created_slugs.append(slug_b)

        with pytest.raises(AppError) as dup_create:
            mysql_repo.create(_make_agent(slug_a, "Duplicate A", t2))
        assert dup_create.value.code == "agent_slug_conflict"
        assert dup_create.value.status_code == 409

        listed = mysql_repo.list_agents()
        listed_slugs = [item.slug for item in listed]
        assert slug_a in listed_slugs
        assert slug_b in listed_slugs
        assert listed_slugs.index(slug_b) < listed_slugs.index(slug_a)

        fetched_a = mysql_repo.get_by_slug(slug_a)
        assert fetched_a is not None
        fetched_a.name = "Integration Agent A Updated"
        fetched_a.version += 1
        updated_a = mysql_repo.update(fetched_a)
        assert updated_a.name == "Integration Agent A Updated"
        assert updated_a.version == 2

        reloaded_a = mysql_repo.get_by_slug(slug_a)
        assert reloaded_a is not None
        assert reloaded_a.name == "Integration Agent A Updated"
        assert reloaded_a.version == 2

        fetched_b = mysql_repo.get_by_slug(slug_b)
        assert fetched_b is not None
        fetched_b.slug = slug_a
        with pytest.raises(AppError) as dup_update:
            mysql_repo.update(fetched_b)
        assert dup_update.value.code == "agent_slug_conflict"
        assert dup_update.value.status_code == 409

        assert mysql_repo.get_by_slug(slug_b) is not None

        r1_time = datetime(2026, 12, 25, 11, 0, 0, tzinfo=UTC)
        r2_time = datetime(2026, 12, 25, 11, 0, 5, tzinfo=UTC)
        r3_time = datetime(2026, 12, 25, 11, 0, 10, tzinfo=UTC)

        for idx, ts in enumerate((r1_time, r2_time, r3_time), start=1):
            persisted = mysql_repo.create_run(
                AgentRunRecord(
                    agent_id=agent_a.id,
                    provider_slug="demo",
                    provider_id=None,
                    status="succeeded",
                    is_demo=True,
                    prompt_tokens=10 + idx,
                    completion_tokens=20 + idx,
                    latency_ms=15,
                    correlation_id=f"it-corr-{suffix}-{idx}",
                    result_summary_json={"step": idx, "model": "demo/deterministic-v1"},
                    created_at=ts,
                )
            )
            assert persisted is True

        recent_runs = mysql_repo.list_runs(agent_a.id, limit=2)
        assert len(recent_runs) == 2
        assert [r.correlation_id for r in recent_runs] == [
            f"it-corr-{suffix}-3",
            f"it-corr-{suffix}-2",
        ]

        invalid_run = mysql_repo.create_run(
            AgentRunRecord(
                agent_id=f"missing-{uuid4()}",
                provider_slug="demo",
                status="failed",
                is_demo=True,
                correlation_id=f"it-bad-fk-{suffix}",
            )
        )
        assert invalid_run is False

        assert mysql_repo.delete(slug_a) is True
        created_slugs.remove(slug_a)
        assert mysql_repo.get_by_slug(slug_a) is None
        assert mysql_repo.delete(slug_a) is False

        gen = get_db_session()
        session = next(gen)
        try:
            remaining = session.execute(
                text("SELECT COUNT(*) FROM agent_runs WHERE agent_id = :agent_id"),
                {"agent_id": agent_a.id},
            ).scalar_one()
            assert remaining == 0
        finally:
            gen.close()
    finally:
        for slug in created_slugs:
            mysql_repo.delete(slug)
