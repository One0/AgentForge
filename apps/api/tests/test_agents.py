"""Policy, ORM metadata, repository, CRUD, and dry-run tests for Agent Studio."""

from collections.abc import Generator
from datetime import UTC, datetime
from unittest.mock import MagicMock
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pydantic_settings import SettingsConfigDict
from sqlalchemy import Table
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.main import create_app
from agentforge_api.modules.agents.models import AgentRecord, AgentRunRecord
from agentforge_api.modules.agents.permissions import validate_permissions
from agentforge_api.modules.agents.repository import SqlAlchemyAgentRepository
from agentforge_api.modules.agents.router import get_agent_service
from agentforge_api.modules.agents.service import AgentService
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.providers.adapters.base import ProviderAdapter
from agentforge_api.modules.providers.adapters.demo import DemoAdapter
from agentforge_api.modules.providers.adapters.openai_cloud import OpenAICloudAdapter
from agentforge_api.modules.providers.service import ModelGatewayService


class _IsolatedSettings(Settings):
    model_config = SettingsConfigDict(
        env_file=None,
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )


class _InMemoryAgentRepo:
    def __init__(self) -> None:
        self.agents: dict[str, AgentRecord] = {}
        self.runs: list[AgentRunRecord] = []

    def list_agents(self) -> list[AgentRecord]:
        return list(reversed(list(self.agents.values())))

    def get_by_slug(self, slug: str) -> AgentRecord | None:
        return self.agents.get(slug)

    def create(self, record: AgentRecord) -> AgentRecord:
        if record.slug in self.agents:
            raise AppError(
                code="agent_slug_conflict",
                status_code=409,
                message=f"An agent with slug '{record.slug}' already exists.",
            )
        now = datetime.now(UTC)
        record.id = record.id or str(uuid4())
        record.created_at = now
        record.updated_at = now
        self.agents[record.slug] = record
        return record

    def update(self, record: AgentRecord) -> AgentRecord:
        record.updated_at = datetime.now(UTC)
        self.agents[record.slug] = record
        return record

    def delete(self, slug: str) -> bool:
        return self.agents.pop(slug, None) is not None

    def create_run(self, record: AgentRunRecord) -> bool:
        record.id = record.id or str(uuid4())
        record.created_at = datetime.now(UTC)
        self.runs.append(record)
        return True

    def list_runs(self, agent_id: str, limit: int) -> list[AgentRunRecord]:
        matched = [run for run in self.runs if run.agent_id == agent_id]
        return list(reversed(matched))[:limit]


def _fake_session_gen(mock_session: MagicMock) -> Generator[Session]:
    try:
        yield mock_session
    finally:
        mock_session.close()


def test_validate_permissions_enforces_least_privilege() -> None:
    assert validate_permissions(["repo:read", " repo:read ", "models:generate"]) == [
        "repo:read",
        "models:generate",
    ]
    for blocked in ("shell:exec", "git:push", "git:merge", "fs:delete", "cloud:egress_override"):
        with pytest.raises(AppError) as exc_info:
            validate_permissions([blocked])
        assert exc_info.value.code == "permission_denied_by_policy"
        assert exc_info.value.status_code == 400

    with pytest.raises(AppError) as unknown_exc:
        validate_permissions(["db:drop_all"])
    assert unknown_exc.value.code == "invalid_permission_scope"


def test_agent_models_define_expected_mysql_constraints() -> None:
    agents_table = AgentRecord.__table__
    runs_table = AgentRunRecord.__table__
    assert isinstance(agents_table, Table)
    assert isinstance(runs_table, Table)
    assert agents_table.name == "agents"
    assert runs_table.name == "agent_runs"
    check_names = {c.name for c in agents_table.constraints if c.name}
    assert "ck_agents_max_tokens_range" in check_names
    assert "ck_agents_max_steps_range" in check_names
    assert "ck_agents_timeout_range" in check_names
    assert "ck_agents_version_positive" in check_names


def test_agent_studio_crud_and_dry_run_lifecycle() -> None:
    repo = _InMemoryAgentRepo()
    audits: list[AuditLogRecord] = []
    fake_key = "sk-" + "Agent" * 4

    def cloud_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": []})

    settings = _IsolatedSettings(
        agentforge_env="test",
        agentforge_allow_cloud_egress=False,
        openai_api_key=SecretStr(fake_key),
    )
    adapters: dict[str, ProviderAdapter] = {
        "demo": DemoAdapter(),
        "openai": OpenAICloudAdapter(
            api_key_loader=lambda: fake_key,
            max_retries=0,
            transport=httpx.MockTransport(cloud_handler),
        ),
    }
    gateway = ModelGatewayService(settings, adapters=adapters, audit_writer=lambda _rec: True)

    def capture_audit(rec: AuditLogRecord) -> bool:
        audits.append(rec)
        return True

    service = AgentService(
        settings,
        repository=repo,
        gateway=gateway,
        audit_writer=capture_audit,
    )
    app = create_app(settings)
    app.dependency_overrides[get_agent_service] = lambda: service
    client = TestClient(app)

    empty = client.get("/api/v1/agents")
    assert empty.status_code == 200
    assert "shell:exec" in empty.json()["blocked_permissions"]
    assert empty.json()["agents"] == []

    bad_perm = client.post(
        "/api/v1/agents",
        json={
            "slug": "unsafe-agent",
            "name": "Unsafe",
            "role": "coder",
            "system_prompt": "Run commands",
            "permissions": ["repo:read", "shell:exec"],
        },
    )
    assert bad_perm.status_code == 400
    assert bad_perm.json()["error"]["code"] == "permission_denied_by_policy"

    bad_provider = client.post(
        "/api/v1/agents",
        json={
            "slug": "bad-provider",
            "name": "Bad Provider",
            "role": "planner",
            "provider_slug": "unknown",
            "system_prompt": "Plan",
        },
    )
    assert bad_provider.status_code == 404

    created = client.post(
        "/api/v1/agents",
        json={
            "slug": "code-reviewer",
            "name": "Code Reviewer",
            "role": "reviewer",
            "provider_slug": "demo",
            "system_prompt": "Review code diffs strictly.",
            "max_tokens": 256,
            "max_steps": 4,
            "timeout_seconds": 20,
        },
    )
    assert created.status_code == 201
    assert created.json()["version"] == 1
    assert created.json()["model_name"] == "demo/deterministic-v1"

    dup = client.post(
        "/api/v1/agents",
        json={
            "slug": "code-reviewer",
            "name": "Duplicate",
            "role": "reviewer",
            "system_prompt": "Dup",
        },
    )
    assert dup.status_code == 409

    fetched = client.get("/api/v1/agents/code-reviewer")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Code Reviewer"

    secret_task = "Sensitive private diff task string"
    dry_run = client.post(
        "/api/v1/agents/code-reviewer/dry-run",
        json={"task_prompt": secret_task, "max_tokens": 1024},
    )
    assert dry_run.status_code == 200
    body = dry_run.json()
    assert body["is_demo"] is True
    assert body["effective_max_tokens"] == 256
    assert body["run_persisted"] is True
    assert body["audit_persisted"] is True

    runs = client.get("/api/v1/agents/code-reviewer/runs")
    assert runs.status_code == 200
    assert len(runs.json()["runs"]) == 1
    assert secret_task not in runs.text
    assert secret_task not in str(audits[-1].details_json)

    patched = client.patch(
        "/api/v1/agents/code-reviewer",
        json={"provider_slug": "openai", "max_tokens": 300},
    )
    assert patched.status_code == 200
    assert patched.json()["version"] == 2
    assert patched.json()["provider_slug"] == "openai"

    full_patch = client.patch(
        "/api/v1/agents/code-reviewer",
        json={
            "name": "Code Reviewer v2",
            "role": "security-reviewer",
            "model_name": "gpt-4.1-mini",
            "system_prompt": "Review diffs with strict bounds.",
            "max_steps": 6,
            "timeout_seconds": 25,
            "permissions": ["repo:read", "audit:read"],
        },
    )
    assert full_patch.status_code == 200
    assert full_patch.json()["version"] == 3
    assert full_patch.json()["name"] == "Code Reviewer v2"
    assert full_patch.json()["max_steps"] == 6
    assert full_patch.json()["permissions"] == ["repo:read", "audit:read"]

    denied = client.post(
        "/api/v1/agents/code-reviewer/dry-run",
        json={"task_prompt": "Try cloud egress"},
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "cloud_egress_denied"
    latest_runs = client.get("/api/v1/agents/code-reviewer/runs").json()["runs"]
    assert latest_runs[0]["status"] == "denied"
    assert latest_runs[0]["result_summary_json"] == {"error_code": "cloud_egress_denied"}

    deleted = client.delete("/api/v1/agents/code-reviewer")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True
    assert client.get("/api/v1/agents/code-reviewer").status_code == 404
    assert client.delete("/api/v1/agents/code-reviewer").status_code == 404


def test_sqlalchemy_repository_handles_unconfigured_and_errors() -> None:
    unconfigured = _IsolatedSettings(mysql_password=SecretStr(""))
    repo_no_db = SqlAlchemyAgentRepository(unconfigured)
    with pytest.raises(AppError) as exc_info:
        repo_no_db.list_agents()
    assert exc_info.value.status_code == 503

    dummy_run = AgentRunRecord(
        agent_id="a1",
        provider_slug="demo",
        status="succeeded",
        is_demo=True,
        correlation_id="c1",
    )
    assert repo_no_db.create_run(dummy_run) is False

    configured = _IsolatedSettings(mysql_password=SecretStr("local-pass"))
    mock_session = MagicMock()
    mock_session.commit.side_effect = IntegrityError("dup", {}, Exception("dup"))
    repo = SqlAlchemyAgentRepository(
        configured,
        session_factory=lambda: _fake_session_gen(mock_session),
    )
    dummy_agent = AgentRecord(
        slug="dup-agent",
        name="Dup",
        role="planner",
        provider_slug="demo",
        model_name="demo/deterministic-v1",
        system_prompt="Plan",
        permissions_json=["repo:read"],
    )
    with pytest.raises(AppError) as dup_exc:
        repo.create(dummy_agent)
    assert dup_exc.value.status_code == 409
    mock_session.rollback.assert_called_once()
    mock_session.close.assert_called_once()

    err_session = MagicMock()
    err_session.commit.side_effect = SQLAlchemyError("down")
    repo_err = SqlAlchemyAgentRepository(
        configured,
        session_factory=lambda: _fake_session_gen(err_session),
    )
    assert repo_err.create_run(dummy_run) is False
    err_session.rollback.assert_called_once()
    err_session.close.assert_called_once()

    ok_session = MagicMock()
    ok_session.scalars.return_value.first.return_value = None
    repo_ok = SqlAlchemyAgentRepository(
        configured,
        session_factory=lambda: _fake_session_gen(ok_session),
    )
    assert repo_ok.delete("missing") is False
    ok_session.close.assert_called_once()


def test_agent_foreign_keys_resolve_in_metadata() -> None:
    resolved = 0
    for table in (AgentRecord.__table__, AgentRunRecord.__table__):
        assert isinstance(table, Table)
        for fk in table.foreign_keys:
            assert fk.column.table.name in {"providers", "agents"}
            resolved += 1
    assert resolved == 3
