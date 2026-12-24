"""Integration tests for health, system status, security headers, and error envelopes."""

from fastapi.testclient import TestClient
from pydantic import BaseModel, SecretStr
from pydantic_settings import SettingsConfigDict

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.main import create_app


class _IsolatedSettings(Settings):
    model_config = SettingsConfigDict(
        env_file=None,
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )


def test_health_endpoint_returns_honest_checks_and_security_headers() -> None:
    app = create_app(_IsolatedSettings(agentforge_env="test"))
    client = TestClient(app)

    response = client.get("/health", headers={"X-Correlation-ID": "valid_id-01"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "agentforge-api"
    assert body["demo_mode"] is True
    assert body["cloud_egress_allowed"] is False
    assert body["checks"] == {"api": "ok", "database": "not_checked", "lm_studio": "not_checked"}
    assert body["correlation_id"] == "valid_id-01"
    assert response.headers["X-Correlation-ID"] == "valid_id-01"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["Cache-Control"] == "no-store"


def test_invalid_correlation_id_is_replaced() -> None:
    app = create_app(_IsolatedSettings(agentforge_env="test"))
    client = TestClient(app)

    response = client.get("/health", headers={"X-Correlation-ID": "bad id; drop table"})

    assert response.status_code == 200
    cid = response.headers["X-Correlation-ID"]
    assert cid != "bad id; drop table"
    assert len(cid) == 32


def test_system_status_hides_secret_values() -> None:
    fake_key = "sk-" + "Hide" * 6
    app = create_app(
        _IsolatedSettings(
            agentforge_env="test",
            openai_api_key=SecretStr(fake_key),
            mysql_password=SecretStr("db-secret-pass"),
        )
    )
    client = TestClient(app)

    response = client.get("/api/v1/system/status")

    assert response.status_code == 200
    assert fake_key not in response.text
    assert "db-secret-pass" not in response.text
    assert response.json()["providers_configured"]["openai"] is True
    assert response.json()["database_password_configured"] is True


def test_structured_error_handlers_and_production_docs_disabled() -> None:
    app = create_app(_IsolatedSettings(agentforge_env="production"))

    class _Item(BaseModel):
        count: int

    @app.get("/test/app-error")
    async def trigger_app_error() -> None:
        raise AppError(
            code="policy_denied",
            message="Denied",
            status_code=403,
            details={"api_key": "must-redact"},
        )

    @app.post("/test/validate")
    async def trigger_validation(item: _Item) -> _Item:
        return item

    @app.get("/test/crash")
    async def trigger_crash() -> None:
        raise RuntimeError("sensitive internal detail " + "sk-" + "Crash" * 5)

    client = TestClient(app, raise_server_exceptions=False)

    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404

    not_found = client.get("/does-not-exist")
    assert not_found.status_code == 404
    assert not_found.json()["error"]["code"] == "http_error"

    app_err = client.get("/test/app-error")
    assert app_err.status_code == 403
    assert app_err.json()["error"]["details"] == {"api_key": "[REDACTED]"}

    invalid = client.post("/test/validate", json={"count": "not-an-int"})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "validation_error"

    crash = client.get("/test/crash")
    assert crash.status_code == 500
    assert "sensitive internal detail" not in crash.text
    assert crash.json()["error"]["code"] == "internal_server_error"
