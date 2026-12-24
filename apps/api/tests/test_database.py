"""Tests for database URL safety, readiness probe, session lifecycle, and domain models."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pydantic_settings import SettingsConfigDict
from sqlalchemy import Table
from sqlalchemy.exc import OperationalError

from agentforge_api.core import database
from agentforge_api.core.config import Settings
from agentforge_api.main import create_app
from agentforge_api.modules.audit.models import AuditLogRecord, build_audit_log
from agentforge_api.modules.providers.models import ProviderRecord


class _IsolatedSettings(Settings):
    model_config = SettingsConfigDict(
        env_file=None,
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )


def test_build_mysql_url_escapes_special_characters_safely() -> None:
    settings = _IsolatedSettings(
        mysql_host="127.0.0.1",
        mysql_port=3307,
        mysql_database="agentforge",
        mysql_user="agentforge_app",
        mysql_password=SecretStr("p@ss:/with?chars#1"),
    )

    url = database.build_mysql_url(settings)

    assert url.drivername == "mysql+pymysql"
    assert url.host == "127.0.0.1"
    assert url.port == 3307
    assert url.database == "agentforge"
    assert url.query == {"charset": "utf8mb4"}
    assert "p@ss" not in url.render_as_string(hide_password=True)
    assert url.password == "p@ss:/with?chars#1"


def test_check_database_connection_returns_not_configured_without_password() -> None:
    settings = _IsolatedSettings(mysql_password=SecretStr(""))
    assert database.check_database_connection(settings) == "not_configured"


def test_check_database_connection_handles_ok_and_error(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = _IsolatedSettings(mysql_password=SecretStr("local-test-val"))

    ok_engine = MagicMock()
    ok_conn = MagicMock()
    ok_engine.connect.return_value.__enter__.return_value = ok_conn
    monkeypatch.setattr(database, "create_db_engine", lambda _s: ok_engine)

    assert database.check_database_connection(settings) == "ok"
    ok_conn.execute.assert_called_once()
    ok_engine.dispose.assert_called_once()

    err_engine = MagicMock()
    err_engine.connect.side_effect = OperationalError("SELECT 1", {}, Exception("refused"))
    monkeypatch.setattr(database, "create_db_engine", lambda _s: err_engine)

    assert database.check_database_connection(settings) == "error"
    err_engine.dispose.assert_called_once()


def test_engine_cache_and_session_lifecycle(monkeypatch: pytest.MonkeyPatch) -> None:
    database.reset_engine()
    fake_engine = MagicMock()
    fake_session = MagicMock()
    fake_factory = MagicMock(return_value=fake_session)
    monkeypatch.setattr(database, "create_db_engine", lambda _s: fake_engine)
    monkeypatch.setattr(database, "sessionmaker", lambda **_kw: fake_factory)

    settings = _IsolatedSettings(mysql_password=SecretStr("local-test-val"))
    first = database.get_engine(settings)
    second = database.get_engine(settings)
    assert first is second

    gen = database.get_db_session()
    yielded = next(gen)
    assert yielded is fake_session
    with pytest.raises(StopIteration):
        next(gen)
    fake_session.close.assert_called_once()

    database.reset_engine()
    fake_engine.dispose.assert_called_once()


def test_readiness_endpoint_modes(monkeypatch: pytest.MonkeyPatch) -> None:
    demo_app = create_app(_IsolatedSettings(agentforge_env="test", agentforge_demo_mode=True))
    demo_resp = TestClient(demo_app).get("/health/ready")
    assert demo_resp.status_code == 200
    assert demo_resp.json()["ready"] is True
    assert demo_resp.json()["status"] == "degraded"
    assert demo_resp.json()["checks"]["database"] == "not_configured"

    strict_app = create_app(_IsolatedSettings(agentforge_env="test", agentforge_demo_mode=False))
    strict_resp = TestClient(strict_app).get("/health/ready")
    assert strict_resp.status_code == 503
    assert strict_resp.json()["ready"] is False
    assert strict_resp.json()["checks"]["database"] == "not_configured"

    from agentforge_api.modules.health import router as health_router

    monkeypatch.setattr(health_router, "check_database_connection", lambda _s: "ok")
    ok_resp = TestClient(strict_app).get("/health/ready")
    assert ok_resp.status_code == 200
    assert ok_resp.json()["ready"] is True
    assert ok_resp.json()["status"] == "ok"
    assert ok_resp.json()["checks"]["database"] == "ok"

    monkeypatch.setattr(health_router, "check_database_connection", lambda _s: "error")
    err_resp = TestClient(demo_app).get("/health/ready")
    assert err_resp.status_code == 503
    assert err_resp.json()["ready"] is False
    assert err_resp.json()["checks"]["database"] == "error"


def test_provider_and_audit_models_enforce_security_metadata() -> None:
    provider_table = ProviderRecord.__table__
    assert isinstance(provider_table, Table)
    provider_cols = set(provider_table.columns.keys())
    assert "api_key_env_var" in provider_cols
    assert "api_key" not in provider_cols
    constraint_names = {c.name for c in provider_table.constraints}
    assert "ck_providers_timeout_positive" in constraint_names
    assert "ck_providers_max_retries_range" in constraint_names

    fake_token = "sk-" + "Audit" * 5
    entry = build_audit_log(
        event_type="provider.updated",
        actor_type="user",
        actor_id="owner",
        resource_type="provider",
        resource_id="lm-studio-local",
        outcome="success",
        correlation_id="corr-001",
        details={"api_key": fake_token, "max_tokens": 2048, "note": f"used {fake_token}"},
    )
    assert isinstance(entry, AuditLogRecord)
    assert entry.details_json == {
        "api_key": "[REDACTED]",
        "max_tokens": 2048,
        "note": "used [REDACTED]",
    }
