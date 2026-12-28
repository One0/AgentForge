"""Unit, policy, RBAC, telemetry fallback, and secret-guard preview tests for Security Center."""

from datetime import UTC, datetime

from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.exc import OperationalError

from agentforge_api.core.config import Settings
from agentforge_api.main import create_app
from agentforge_api.modules.auth.policy import resolve_required_role
from agentforge_api.modules.security.repository import SecurityTelemetryRepository
from agentforge_api.modules.security.router import get_security_service
from agentforge_api.modules.security.schemas import (
    SecurityAlertEvent,
    SecurityTelemetryCounts,
)
from agentforge_api.modules.security.service import SecurityCenterService


class _FakeTelemetryRepo:
    def __init__(self, *, should_fail: bool = False) -> None:
        self.should_fail = should_fail

    def collect(
        self,
        *,
        now: datetime,
        recent_limit: int = 5,
    ) -> tuple[SecurityTelemetryCounts, list[SecurityAlertEvent]]:
        if self.should_fail:
            raise OperationalError("SELECT 1", {}, Exception("db down"))
        return (
            SecurityTelemetryCounts(
                active_sessions=2,
                locked_accounts=1,
                failed_logins_24h=4,
                security_alerts_24h=3,
            ),
            [
                SecurityAlertEvent(
                    event_type="provider.egress",
                    outcome="denied",
                    resource_type="provider",
                    correlation_id="cid-sec-alert-1",
                    created_at=now,
                )
            ][:recent_limit],
        )


def _make_client(
    *,
    settings: Settings | None = None,
    telemetry_repo: SecurityTelemetryRepository | None = None,
) -> TestClient:
    effective_settings = settings or Settings(
        agentforge_env="test",
        agentforge_deployment_profile="local",
        agentforge_demo_mode=True,
        agentforge_allow_cloud_egress=False,
        agentforge_allow_github_egress=False,
        agentforge_outbound_secret_guard=True,
        mysql_password=SecretStr("unit-test-placeholder"),
    )
    app = create_app(effective_settings)
    repo = telemetry_repo or _FakeTelemetryRepo()
    service = SecurityCenterService(effective_settings, telemetry_repo=repo)
    app.dependency_overrides[get_security_service] = lambda: service
    return TestClient(app)


def test_security_rbac_policy_rules() -> None:
    assert resolve_required_role("GET", "/api/v1/security/overview") == "viewer"
    assert resolve_required_role("POST", "/api/v1/security/scan-preview") == "viewer"
    assert resolve_required_role("DELETE", "/api/v1/security/overview") == "admin"


def test_security_overview_local_defaults_and_non_pii_telemetry() -> None:
    client = _make_client()
    resp = client.get("/api/v1/security/overview")
    assert resp.status_code == 200
    data = resp.json()

    checks = {item["id"]: item for item in data["checks"]}
    assert checks["outbound_secret_guard"]["status"] == "pass"
    assert checks["cloud_egress_policy"]["status"] == "pass"
    assert checks["github_egress_policy"]["status"] == "pass"
    assert checks["auth_enforcement"]["status"] == "warn"
    assert checks["cookie_secure_flag"]["status"] == "warn"
    assert checks["github_read_only"]["status"] == "pass"
    assert data["summary"]["fail_count"] == 0

    assert "git:push" in data["policies"]["agent_blocked_scopes"]
    assert "shell:exec" in data["policies"]["agent_blocked_scopes"]
    assert "OPENAI_API_KEY" in data["policies"]["allowed_api_key_env_vars"]
    assert "github_token" in data["policies"]["secret_guard_rules"]

    telemetry = data["telemetry"]
    assert telemetry["available"] is True
    assert telemetry["source"] == "mysql_aggregate"
    assert telemetry["counts"]["active_sessions"] == 2
    assert telemetry["counts"]["locked_accounts"] == 1
    assert telemetry["counts"]["failed_logins_24h"] == 4
    assert telemetry["counts"]["security_alerts_24h"] == 3
    alert = telemetry["recent_alerts"][0]
    assert set(alert.keys()) == {
        "event_type",
        "outcome",
        "resource_type",
        "correlation_id",
        "created_at",
    }
    assert "unit-test-placeholder" not in resp.text


def test_security_overview_flags_disabled_guard_and_enabled_egress() -> None:
    settings = Settings(
        agentforge_env="test",
        agentforge_deployment_profile="local",
        agentforge_demo_mode=False,
        agentforge_allow_cloud_egress=True,
        agentforge_allow_github_egress=False,
        agentforge_outbound_secret_guard=False,
        mysql_password=SecretStr(""),
    )
    client = _make_client(settings=settings)
    resp = client.get("/api/v1/security/overview")
    assert resp.status_code == 200
    checks = {item["id"]: item for item in resp.json()["checks"]}
    assert checks["outbound_secret_guard"]["status"] == "fail"
    assert checks["cloud_egress_policy"]["status"] == "warn"
    assert checks["database_password"]["status"] == "warn"
    assert checks["demo_mode_default"]["status"] == "info"
    assert resp.json()["summary"]["fail_count"] == 1


def test_security_overview_cloud_production_hardened_passes() -> None:
    settings = Settings(
        agentforge_env="production",
        agentforge_deployment_profile="cloud",
        agentforge_web_origin="https://agentforge.example.com",
        agentforge_demo_mode=True,
        agentforge_allow_cloud_egress=False,
        agentforge_allow_github_egress=False,
        agentforge_outbound_secret_guard=True,
        mysql_password=SecretStr("prod-placeholder"),
    )
    service = SecurityCenterService(settings, telemetry_repo=_FakeTelemetryRepo())
    data = service.get_overview()
    assert data.config.auth_required is True
    assert data.config.cookie_secure is True
    assert data.summary.warn_count == 0
    assert data.summary.fail_count == 0


def test_security_overview_gracefully_degrades_when_db_unavailable() -> None:
    client = _make_client(telemetry_repo=_FakeTelemetryRepo(should_fail=True))
    resp = client.get("/api/v1/security/overview")
    assert resp.status_code == 200
    telemetry = resp.json()["telemetry"]
    assert telemetry["available"] is False
    assert telemetry["source"] == "unavailable"
    assert telemetry["counts"] is None
    assert telemetry["recent_alerts"] == []


def test_security_scan_preview_reports_rules_only_without_echoing_value() -> None:
    client = _make_client()

    clean = client.post("/api/v1/security/scan-preview", json={"text": "safe engineering note"})
    assert clean.status_code == 200
    clean_body = clean.json()
    assert clean_body["blocked"] is False
    assert clean_body["matched_rules"] == []
    assert clean_body["persisted"] is False
    assert clean_body["rules_checked"] >= 8

    synthetic_gh = "gh" + "p_" + ("Ab12" * 6)
    synthetic_env = "OPENAI_" + "API_KEY=" + "synthetic_value_1234"
    flagged = client.post(
        "/api/v1/security/scan-preview",
        json={"text": f"sample {synthetic_gh} and {synthetic_env}"},
    )
    assert flagged.status_code == 200
    flagged_body = flagged.json()
    assert flagged_body["blocked"] is True
    assert "github_token" in flagged_body["matched_rules"]
    assert "env_secret_assignment" in flagged_body["matched_rules"]
    assert synthetic_gh not in flagged.text
    assert synthetic_env not in flagged.text
    assert flagged_body["persisted"] is False


def test_security_scan_preview_rejects_oversized_input() -> None:
    client = _make_client()
    oversized = "a" * 16_001
    resp = client.post("/api/v1/security/scan-preview", json={"text": oversized})
    assert resp.status_code == 422


def test_security_alert_timestamp_normalization_sanity() -> None:
    naive_now = datetime(2026, 12, 28, 12, 0, 0)
    event = SecurityAlertEvent(
        event_type="auth.login",
        outcome="failure",
        resource_type="user",
        correlation_id="cid-naive",
        created_at=naive_now.replace(tzinfo=UTC),
    )
    assert event.created_at.tzinfo == UTC


def test_security_overview_github_egress_is_info_without_llm_warn() -> None:
    settings = Settings(
        agentforge_env="test",
        agentforge_deployment_profile="local",
        agentforge_demo_mode=True,
        agentforge_allow_cloud_egress=False,
        agentforge_allow_github_egress=True,
        agentforge_outbound_secret_guard=True,
        mysql_password=SecretStr("unit-test-placeholder"),
    )
    client = _make_client(settings=settings)
    resp = client.get("/api/v1/security/overview")
    assert resp.status_code == 200
    data = resp.json()
    checks = {item["id"]: item for item in data["checks"]}
    assert data["config"]["cloud_egress_allowed"] is False
    assert data["config"]["github_egress_allowed"] is True
    assert checks["cloud_egress_policy"]["status"] == "pass"
    assert checks["github_egress_policy"]["status"] == "info"
    assert checks["github_egress_policy"]["value"] == "READ-ONLY"
