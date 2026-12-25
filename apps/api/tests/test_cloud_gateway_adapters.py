"""Unit tests for Anthropic/Gemini adapters and outbound guard gateway wiring."""

import asyncio
import json
from datetime import UTC, datetime
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.main import create_app
from agentforge_api.modules.agents.models import AgentRecord, AgentRunRecord
from agentforge_api.modules.agents.schemas import AgentDryRunRequest
from agentforge_api.modules.agents.service import AgentService
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.providers.adapters.anthropic_cloud import (
    AnthropicCloudAdapter,
    parse_anthropic_message_payload,
    parse_anthropic_models_payload,
)
from agentforge_api.modules.providers.adapters.base import ModelRequest
from agentforge_api.modules.providers.adapters.demo import DemoAdapter
from agentforge_api.modules.providers.adapters.gemini_cloud import (
    GeminiCloudAdapter,
    parse_gemini_generate_payload,
    parse_gemini_models_payload,
    validate_gemini_model_id,
)
from agentforge_api.modules.providers.adapters.openai_cloud import OpenAICloudAdapter
from agentforge_api.modules.providers.schemas import GenerateRequest
from agentforge_api.modules.providers.service import (
    ModelGatewayService,
    build_default_adapters,
)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _fake_request(model: str, system_prompt: str | None = "Be concise.") -> ModelRequest:
    return ModelRequest(
        model=model,
        prompt="Outline the next release check.",
        system_prompt=system_prompt,
        max_tokens=256,
        temperature=0.2,
        timeout_seconds=10.0,
    )


class _FakeAgentRepo:
    def __init__(self) -> None:
        self.agents: dict[str, AgentRecord] = {}
        self.runs: list[AgentRunRecord] = []

    def list_agents(self) -> list[AgentRecord]:
        return list(self.agents.values())

    def get_by_slug(self, slug: str) -> AgentRecord | None:
        for record in self.agents.values():
            if record.slug == slug:
                return record
        return None

    def create(self, record: AgentRecord) -> AgentRecord:
        record.id = record.id or str(uuid4())
        now = _utc_now()
        record.created_at = now
        record.updated_at = now
        self.agents[record.id] = record
        return record

    def update(self, record: AgentRecord) -> AgentRecord:
        record.updated_at = _utc_now()
        self.agents[record.id] = record
        return record

    def delete(self, slug: str) -> bool:
        target = self.get_by_slug(slug)
        if target is None:
            return False
        del self.agents[target.id]
        return True

    def create_run(self, record: AgentRunRecord) -> bool:
        record.id = record.id or str(uuid4())
        record.created_at = _utc_now()
        self.runs.append(record)
        return True

    def list_runs(self, agent_id: str, limit: int = 20) -> list[AgentRunRecord]:
        matched = [r for r in self.runs if r.agent_id == agent_id]
        return matched[-limit:]


def test_default_adapters_register_cloud_trio_and_block_egress_by_default() -> None:
    cfg = Settings(_env_file=None)
    adapters = build_default_adapters(cfg)
    assert list(adapters.keys()) == ["demo", "lm-studio", "openai", "anthropic", "gemini"]

    client = TestClient(create_app(cfg))
    res = client.get("/api/v1/providers")
    assert res.status_code == 200
    by_slug = {item["slug"]: item for item in res.json()["providers"]}
    for slug in ("openai", "anthropic", "gemini"):
        assert by_slug[slug]["is_local"] is False
        assert by_slug[slug]["egress_blocked"] is True


def test_anthropic_adapter_mock_transport_headers_and_errors() -> None:
    missing = AnthropicCloudAdapter(api_key_loader=lambda: None)
    with pytest.raises(AppError) as missing_exc:
        asyncio.run(missing.list_models(5.0))
    assert missing_exc.value.code == "provider_key_missing"
    assert missing_exc.value.status_code == 400

    fake_key = "sk-" + "ant-" + ("k" * 24)
    seen: list[tuple[str, str, dict[str, str], str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(
            (
                request.method,
                str(request.url),
                dict(request.headers),
                request.content.decode("utf-8"),
            )
        )
        if request.url.path == "/v1/models":
            return httpx.Response(
                200,
                json={"data": [{"id": "claude-sonnet-4-5"}, {"id": "   "}, "ignored"]},
            )
        if request.url.path == "/v1/messages":
            return httpx.Response(
                200,
                json={
                    "model": "claude-sonnet-4-5",
                    "content": [
                        {"type": "thinking", "text": "ignored"},
                        {"type": "text", "text": "Release "},
                        {"type": "text", "text": "ready."},
                    ],
                    "stop_reason": "end_turn",
                    "usage": {"input_tokens": 14, "output_tokens": 6},
                },
            )
        return httpx.Response(404, json={"error": {"message": "not found"}})

    adapter = AnthropicCloudAdapter(
        api_key_loader=lambda: fake_key,
        max_retries=0,
        transport=httpx.MockTransport(handler),
    )
    models = asyncio.run(adapter.list_models(5.0))
    assert [(m.id, m.owned_by) for m in models] == [("claude-sonnet-4-5", "anthropic")]

    health = asyncio.run(adapter.check_connection(5.0))
    assert health.status == "ok"
    assert "1 model(s)" in health.message

    response = asyncio.run(adapter.generate(_fake_request("claude-sonnet-4-5")))
    assert response.content == "Release ready."
    assert response.provider_type == "anthropic"
    assert response.is_demo is False
    assert response.usage.prompt_tokens == 14
    assert response.usage.completion_tokens == 6
    assert response.usage.total_tokens == 20
    assert response.finish_reason == "end_turn"

    msg_method, msg_url, msg_headers, msg_raw = seen[-1]
    assert msg_method == "POST"
    assert msg_url == "https://api.anthropic.com/v1/messages"
    assert msg_headers["x-api-key"] == fake_key
    assert msg_headers["anthropic-version"] == "2023-06-01"
    sent_body = json.loads(msg_raw)
    assert sent_body["system"] == "Be concise."
    assert sent_body["messages"] == [{"role": "user", "content": "Outline the next release check."}]

    def err_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"message": f"Invalid key {fake_key}"}})

    err_adapter = AnthropicCloudAdapter(
        api_key_loader=lambda: fake_key,
        max_retries=0,
        transport=httpx.MockTransport(err_handler),
    )
    err_health = asyncio.run(err_adapter.check_connection(5.0))
    assert err_health.status == "error"
    assert fake_key not in err_health.message

    with pytest.raises(AppError) as bad_models:
        parse_anthropic_models_payload({"data": "nope"})
    assert bad_models.value.code == "provider_invalid_response"

    with pytest.raises(AppError) as bad_msg:
        parse_anthropic_message_payload({}, fallback_model="m", latency_ms=1)
    assert bad_msg.value.code == "provider_invalid_response"

    with pytest.raises(AppError) as bad_models_type:
        parse_anthropic_models_payload([])
    assert bad_models_type.value.code == "provider_invalid_response"

    with pytest.raises(AppError) as bad_msg_type:
        parse_anthropic_message_payload([], fallback_model="m", latency_ms=1)
    assert bad_msg_type.value.code == "provider_invalid_response"


def test_gemini_adapter_mock_transport_headers_model_validation_and_errors() -> None:
    with pytest.raises(AppError) as bad_model:
        validate_gemini_model_id("../admin?foo=bar")
    assert bad_model.value.code == "invalid_model_name"
    assert validate_gemini_model_id("models/gemini-2.5-flash") == "gemini-2.5-flash"

    missing = GeminiCloudAdapter(api_key_loader=lambda: None)
    with pytest.raises(AppError) as missing_exc:
        asyncio.run(missing.list_models(5.0))
    assert missing_exc.value.code == "provider_key_missing"

    fake_key = "AI" + "za" + ("G" * 35)
    seen: list[tuple[str, str, dict[str, str], str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(
            (
                request.method,
                str(request.url),
                dict(request.headers),
                request.content.decode("utf-8"),
            )
        )
        if request.url.path == "/v1beta/models":
            return httpx.Response(
                200,
                json={
                    "models": [
                        {
                            "name": "models/gemini-2.5-flash",
                            "supportedGenerationMethods": ["generateContent"],
                        },
                        {
                            "name": "models/embedding-001",
                            "supportedGenerationMethods": ["embedContent"],
                        },
                    ]
                },
            )
        return httpx.Response(
            200,
            json={
                "modelVersion": "gemini-2.5-flash",
                "candidates": [
                    {
                        "content": {"parts": [{"text": "Plan "}, {"text": "verified."}]},
                        "finishReason": "STOP",
                    }
                ],
                "usageMetadata": {
                    "promptTokenCount": 12,
                    "candidatesTokenCount": 5,
                    "totalTokenCount": 17,
                },
            },
        )

    adapter = GeminiCloudAdapter(
        api_key_loader=lambda: fake_key,
        max_retries=0,
        transport=httpx.MockTransport(handler),
    )
    models = asyncio.run(adapter.list_models(5.0))
    assert [(m.id, m.owned_by) for m in models] == [("gemini-2.5-flash", "google")]
    assert "key=" not in seen[0][1]
    assert seen[0][2]["x-goog-api-key"] == fake_key

    health = asyncio.run(adapter.check_connection(5.0))
    assert health.status == "ok"

    response = asyncio.run(adapter.generate(_fake_request("models/gemini-2.5-flash")))
    assert response.content == "Plan verified."
    assert response.provider_type == "gemini"
    assert response.usage.prompt_tokens == 12
    assert response.usage.completion_tokens == 5
    assert response.usage.total_tokens == 17
    assert response.finish_reason == "STOP"

    gen_method, gen_url, gen_headers, gen_raw = seen[-1]
    assert gen_method == "POST"
    assert gen_url == (
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    )
    assert "key=" not in gen_url
    assert gen_headers["x-goog-api-key"] == fake_key
    body = json.loads(gen_raw)
    assert body["systemInstruction"] == {"parts": [{"text": "Be concise."}]}
    assert body["generationConfig"]["maxOutputTokens"] == 256

    with pytest.raises(AppError) as bad_models:
        parse_gemini_models_payload({"models": "nope"})
    assert bad_models.value.code == "provider_invalid_response"

    with pytest.raises(AppError) as bad_gen:
        parse_gemini_generate_payload({"candidates": []}, fallback_model="m", latency_ms=1)
    assert bad_gen.value.code == "provider_invalid_response"

    with pytest.raises(AppError) as bad_models_type:
        parse_gemini_models_payload([])
    assert bad_models_type.value.code == "provider_invalid_response"

    with pytest.raises(AppError) as bad_gen_type:
        parse_gemini_generate_payload([], fallback_model="m", latency_ms=1)
    assert bad_gen_type.value.code == "provider_invalid_response"


def test_gateway_and_agent_dry_run_block_outbound_secrets_with_audit() -> None:
    calls = 0

    def counting_handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(
            200,
            json={
                "model": "claude-sonnet-4-5",
                "content": [{"type": "text", "text": "ok"}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 2, "output_tokens": 1},
            },
        )

    fake_api_key = "sk-" + "ant-" + ("m" * 24)
    leaked_openai = "sk-" + "proj-" + ("s" * 24)
    leaked_gemini = "AI" + "za" + ("Z" * 35)

    audits: list[AuditLogRecord] = []

    def record_audit(rec: AuditLogRecord) -> bool:
        audits.append(rec)
        return True

    settings = Settings(
        _env_file=None,
        agentforge_allow_cloud_egress=True,
        agentforge_outbound_secret_guard=True,
    )
    gateway = ModelGatewayService(
        settings,
        adapters={
            "demo": DemoAdapter(),
            "openai": OpenAICloudAdapter(
                api_key_loader=lambda: fake_api_key,
                max_retries=0,
                transport=httpx.MockTransport(counting_handler),
            ),
            "anthropic": AnthropicCloudAdapter(
                api_key_loader=lambda: fake_api_key,
                max_retries=0,
                transport=httpx.MockTransport(counting_handler),
            ),
            "gemini": GeminiCloudAdapter(
                api_key_loader=lambda: fake_api_key,
                max_retries=0,
                transport=httpx.MockTransport(counting_handler),
            ),
        },
        audit_writer=record_audit,
    )

    with pytest.raises(AppError) as prompt_block:
        asyncio.run(
            gateway.generate(
                GenerateRequest(
                    provider_slug="anthropic",
                    prompt=f"Debug this key: {leaked_openai}",
                )
            )
        )
    assert prompt_block.value.code == "outbound_secret_detected"
    assert prompt_block.value.status_code == 400
    assert calls == 0
    assert leaked_openai not in prompt_block.value.message
    assert audits[-1].outcome == "denied"
    assert audits[-1].details_json is not None
    assert audits[-1].details_json["matched_rules"] == ["openai_api_key"]
    assert leaked_openai not in str(audits[-1].details_json)

    with pytest.raises(AppError) as sys_block:
        asyncio.run(
            gateway.generate(
                GenerateRequest(
                    provider_slug="gemini",
                    prompt="Hello",
                    system_prompt=f"Token={leaked_gemini}",
                )
            )
        )
    assert sys_block.value.code == "outbound_secret_detected"
    assert calls == 0

    demo_ok = asyncio.run(
        gateway.generate(
            GenerateRequest(
                provider_slug="demo",
                prompt=f"Local-only note {leaked_openai}",
            )
        )
    )
    assert demo_ok.is_demo is True

    cloud_ok = asyncio.run(
        gateway.generate(
            GenerateRequest(
                provider_slug="anthropic",
                prompt="Summarize ADR-0007 trade-offs.",
            )
        )
    )
    assert cloud_ok.content == "ok"
    assert calls == 1

    repo = _FakeAgentRepo()
    agent = repo.create(
        AgentRecord(
            slug="cloud-reviewer",
            name="Cloud Reviewer",
            role="reviewer",
            provider_slug="anthropic",
            provider_id=None,
            model_name="claude-sonnet-4-5",
            system_prompt="Review safely.",
            max_tokens=256,
            max_steps=4,
            timeout_seconds=20,
            permissions_json=["repo:read"],
            version=1,
        )
    )
    agent_service = AgentService(
        settings,
        repository=repo,
        gateway=gateway,
        audit_writer=record_audit,
    )
    with pytest.raises(AppError) as agent_block:
        asyncio.run(
            agent_service.dry_run(
                agent.slug,
                AgentDryRunRequest(task_prompt=f"Check secret {leaked_openai}"),
            )
        )
    assert agent_block.value.code == "outbound_secret_detected"
    assert calls == 1
    assert repo.runs[-1].status == "denied"
    assert repo.runs[-1].result_summary_json == {
        "error_code": "outbound_secret_detected",
        "matched_rules": ["openai_api_key"],
    }
    assert leaked_openai not in str(audits[-1].details_json)
