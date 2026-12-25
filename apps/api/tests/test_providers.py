"""Contract, security (SSRF/egress/env allowlist), and route tests for Model Gateway."""

import asyncio
import json
from unittest.mock import MagicMock

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pydantic_settings import SettingsConfigDict
from sqlalchemy.exc import SQLAlchemyError

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.main import create_app
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.providers import service as provider_service
from agentforge_api.modules.providers.adapters.base import ProviderAdapter
from agentforge_api.modules.providers.adapters.demo import DemoAdapter
from agentforge_api.modules.providers.adapters.lm_studio import LMStudioAdapter
from agentforge_api.modules.providers.adapters.openai_cloud import OpenAICloudAdapter
from agentforge_api.modules.providers.router import get_model_gateway
from agentforge_api.modules.providers.security import (
    resolve_allowed_api_key,
    validate_provider_url,
)
from agentforge_api.modules.providers.service import ModelGatewayService, persist_audit_log


class _IsolatedSettings(Settings):
    model_config = SettingsConfigDict(
        env_file=None,
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )


@pytest.mark.parametrize(
    "good_url",
    [
        "http://127.0.0.1:1234/v1",
        "http://localhost:1234/v1/",
        "http://[::1]:1234/v1",
    ],
)
def test_validate_local_provider_url_accepts_loopback(good_url: str) -> None:
    result = validate_provider_url(good_url, is_local=True)
    assert not result.endswith("/")


@pytest.mark.parametrize(
    "bad_url",
    [
        "file:///etc/passwd",
        "http://user:pass@127.0.0.1:1234/v1",
        "http://127.0.0.1:1234/v1?x=1",
        "http://127.0.0.1:1234/v1#frag",
        "http://169.254.169.254/latest/meta-data",
        "http://0.0.0.0:1234/v1",
        "http://10.0.0.5:1234/v1",
        "http://example.com/v1",
        "http://",
    ],
)
def test_validate_local_provider_url_blocks_ssrf_vectors(bad_url: str) -> None:
    with pytest.raises(AppError):
        validate_provider_url(bad_url, is_local=True)


@pytest.mark.parametrize(
    "bad_cloud_url",
    [
        "http://api.openai.com/v1",
        "https://localhost/v1",
        "https://127.0.0.1/v1",
        "https://10.0.0.1/v1",
        "https://169.254.169.254/v1",
        "https://2130706433/v1",
        "https://0x7f000001/v1",
    ],
)
def test_validate_cloud_provider_url_blocks_unsafe_targets(bad_cloud_url: str) -> None:
    with pytest.raises(AppError):
        validate_provider_url(bad_cloud_url, is_local=False)


def test_validate_cloud_provider_url_enforces_host_allowlist() -> None:
    ok = validate_provider_url(
        "https://api.openai.com/v1/",
        is_local=False,
        allowed_hosts=frozenset({"api.openai.com"}),
    )
    assert ok == "https://api.openai.com/v1"
    with pytest.raises(AppError) as exc_info:
        validate_provider_url(
            "https://evil.example.com/v1",
            is_local=False,
            allowed_hosts=frozenset({"api.openai.com"}),
        )
    assert exc_info.value.code == "ssrf_blocked"


def test_resolve_allowed_api_key_rejects_unapproved_env_vars(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    fake_openai = "sk-" + "Allow" * 4
    settings = _IsolatedSettings(openai_api_key=SecretStr(fake_openai))

    assert resolve_allowed_api_key("OPENAI_API_KEY", settings) == fake_openai
    assert resolve_allowed_api_key("GEMINI_API_KEY", settings) is None

    with pytest.raises(AppError) as exc_info:
        resolve_allowed_api_key("MYSQL_PASSWORD", settings)
    assert exc_info.value.code == "invalid_env_var_reference"


def test_lm_studio_adapter_contract_and_retry_with_mock_transport() -> None:
    attempts = {"count": 0}
    fake_secret = "sk-" + "Leak" * 5

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/models"):
            return httpx.Response(
                200,
                json={
                    "data": [
                        {"id": "nvidia/nemotron-3-nano-4b", "owned_by": "local"},
                        "bad-item",
                        {"id": ""},
                    ]
                },
            )
        attempts["count"] += 1
        if attempts["count"] == 1:
            return httpx.Response(503, text="temporary overload")
        body = json.loads(request.content.decode("utf-8"))
        assert body["model"] == "nvidia/nemotron-3-nano-4b"
        return httpx.Response(
            200,
            json={
                "model": "nvidia/nemotron-3-nano-4b",
                "choices": [{"message": {"content": "hello local"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            },
        )

    adapter = LMStudioAdapter(
        base_url="http://127.0.0.1:1234/v1",
        default_model="nvidia/nemotron-3-nano-4b",
        max_retries=1,
        retry_backoff_seconds=0.0,
        transport=httpx.MockTransport(handler),
    )

    health = asyncio.run(adapter.check_connection(5.0))
    assert health.status == "ok"

    from agentforge_api.modules.providers.adapters.base import ModelRequest

    result = asyncio.run(
        adapter.generate(
            ModelRequest(
                model="nvidia/nemotron-3-nano-4b",
                prompt="hi",
                system_prompt="be concise",
                max_tokens=128,
                temperature=0.2,
                timeout_seconds=5.0,
            )
        )
    )
    assert attempts["count"] == 2
    assert result.content == "hello local"
    assert result.is_demo is False
    assert result.usage.total_tokens == 15

    err_adapter = LMStudioAdapter(
        base_url="http://127.0.0.1:1234/v1",
        default_model="nvidia/nemotron-3-nano-4b",
        max_retries=0,
        transport=httpx.MockTransport(
            lambda _req: httpx.Response(500, text=f"crash token={fake_secret}")
        ),
    )
    with pytest.raises(AppError) as err_info:
        asyncio.run(err_adapter.list_models(5.0))
    assert err_info.value.code == "provider_http_error"
    assert fake_secret not in str(err_info.value.details)

    timeout_adapter = LMStudioAdapter(
        base_url="http://127.0.0.1:1234/v1",
        default_model="nvidia/nemotron-3-nano-4b",
        max_retries=0,
        transport=httpx.MockTransport(
            lambda _req: (_ for _ in ()).throw(httpx.ReadTimeout("timed out"))
        ),
    )
    timeout_health = asyncio.run(timeout_adapter.check_connection(5.0))
    assert timeout_health.status == "unreachable"

    bad_json_adapter = LMStudioAdapter(
        base_url="http://127.0.0.1:1234/v1",
        default_model="nvidia/nemotron-3-nano-4b",
        max_retries=0,
        transport=httpx.MockTransport(lambda _req: httpx.Response(200, text="not-json")),
    )
    bad_health = asyncio.run(bad_json_adapter.check_connection(5.0))
    assert bad_health.status == "error"


def test_openai_cloud_adapter_requires_key_and_uses_mock_transport() -> None:
    missing = OpenAICloudAdapter(api_key_loader=lambda: None, max_retries=0)
    with pytest.raises(AppError) as exc_info:
        asyncio.run(missing.list_models(5.0))
    assert exc_info.value.code == "provider_key_missing"

    fake_key = "sk-" + "Mock" * 5

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("Authorization") == f"Bearer {fake_key}"
        return httpx.Response(200, json={"data": [{"id": "gpt-4.1-mini", "owned_by": "openai"}]})

    adapter = OpenAICloudAdapter(
        api_key_loader=lambda: fake_key,
        max_retries=0,
        transport=httpx.MockTransport(handler),
    )
    health = asyncio.run(adapter.check_connection(5.0))
    assert health.status == "ok"


def test_persist_audit_log_handles_unconfigured_and_db_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = AuditLogRecord(
        event_type="model_gateway.generate",
        actor_type="user",
        actor_id="local-owner",
        resource_type="provider",
        outcome="ok",
        correlation_id="c1",
    )
    assert persist_audit_log(_IsolatedSettings(mysql_password=SecretStr("")), record) is False

    fake_session = MagicMock()
    fake_session.commit.side_effect = SQLAlchemyError("down")

    def fake_gen():  # type: ignore[no-untyped-def]
        try:
            yield fake_session
        finally:
            fake_session.close()

    monkeypatch.setattr(provider_service, "get_db_session", fake_gen)
    ok = persist_audit_log(_IsolatedSettings(mysql_password=SecretStr("local-pass")), record)
    assert ok is False
    fake_session.rollback.assert_called_once()
    fake_session.close.assert_called_once()


def test_gateway_routes_enforce_cloud_egress_and_audit_redaction() -> None:
    recorded: list[AuditLogRecord] = []

    def capture_audit(record: AuditLogRecord) -> bool:
        recorded.append(record)
        return True

    fake_key = "sk-" + "Cloud" * 4

    def cloud_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "gpt-4.1-mini",
                "choices": [{"message": {"content": "cloud ok"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 3, "completion_tokens": 2, "total_tokens": 5},
            },
        )

    settings_blocked = _IsolatedSettings(
        agentforge_env="test",
        agentforge_allow_cloud_egress=False,
        openai_api_key=SecretStr(fake_key),
    )
    app = create_app(settings_blocked)
    adapters: dict[str, ProviderAdapter] = {
        "demo": DemoAdapter(),
        "openai": OpenAICloudAdapter(
            api_key_loader=lambda: fake_key,
            max_retries=0,
            transport=httpx.MockTransport(cloud_handler),
        ),
    }
    service_blocked = ModelGatewayService(
        settings_blocked,
        adapters=adapters,
        audit_writer=capture_audit,
    )
    app.dependency_overrides[get_model_gateway] = lambda: service_blocked
    client = TestClient(app)

    listing = client.get("/api/v1/providers")
    assert listing.status_code == 200
    by_slug = {p["slug"]: p for p in listing.json()["providers"]}
    assert by_slug["openai"]["egress_blocked"] is True
    assert fake_key not in listing.text

    denied_test = client.post("/api/v1/providers/openai/test")
    assert denied_test.status_code == 403
    assert denied_test.json()["error"]["code"] == "cloud_egress_denied"

    denied_gen = client.post(
        "/api/v1/models/generate",
        json={"provider_slug": "openai", "prompt": "secret prompt text"},
    )
    assert denied_gen.status_code == 403

    demo_test = client.post("/api/v1/providers/demo/test")
    assert demo_test.status_code == 200
    assert demo_test.json()["is_demo"] is True

    demo_models = client.get("/api/v1/providers/demo/models")
    assert demo_models.status_code == 200
    assert len(demo_models.json()["models"]) >= 1

    demo_gen = client.post(
        "/api/v1/models/generate",
        json={"provider_slug": "demo", "prompt": "Summarize architecture invariants"},
    )
    assert demo_gen.status_code == 200
    body = demo_gen.json()
    assert body["is_demo"] is True
    assert body["audit_persisted"] is True
    assert "Summarize architecture invariants" not in str(recorded[-1].details_json)

    assert client.post("/api/v1/providers/missing/test").status_code == 404
    assert (
        client.post(
            "/api/v1/models/generate",
            json={"provider_slug": "demo", "prompt": "hi", "max_tokens": 99999},
        ).status_code
        == 422
    )

    settings_allowed = _IsolatedSettings(
        agentforge_env="test",
        agentforge_allow_cloud_egress=True,
        openai_api_key=SecretStr(fake_key),
    )
    service_allowed = ModelGatewayService(
        settings_allowed,
        adapters=adapters,
        audit_writer=capture_audit,
    )
    app.dependency_overrides[get_model_gateway] = lambda: service_allowed
    cloud_gen = client.post(
        "/api/v1/models/generate",
        json={"provider_slug": "openai", "prompt": "ping"},
    )
    assert cloud_gen.status_code == 200
    assert cloud_gen.json()["content"] == "cloud ok"
    assert cloud_gen.json()["is_demo"] is False
