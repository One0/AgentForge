"""Unit tests for cloud budgets, reference cost telemetry, usage reader, and fallback routing."""

import asyncio
from collections.abc import Generator
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.main import create_app
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.providers.adapters.anthropic_cloud import AnthropicCloudAdapter
from agentforge_api.modules.providers.adapters.base import ProviderAdapter
from agentforge_api.modules.providers.adapters.demo import DemoAdapter
from agentforge_api.modules.providers.adapters.gemini_cloud import GeminiCloudAdapter
from agentforge_api.modules.providers.adapters.lm_studio import LMStudioAdapter
from agentforge_api.modules.providers.adapters.openai_cloud import OpenAICloudAdapter
from agentforge_api.modules.providers.budgets import (
    DailyCloudUsage,
    enforce_cloud_budget,
    estimate_cost_usd,
    estimate_prompt_tokens,
)
from agentforge_api.modules.providers.routing import (
    build_routing_candidates,
    is_fallback_eligible,
)
from agentforge_api.modules.providers.schemas import GenerateRequest
from agentforge_api.modules.providers.service import ModelGatewayService
from agentforge_api.modules.providers.usage_repository import read_daily_cloud_usage


def _usage(
    *,
    tokens: int = 0,
    cost: float = 0.0,
    count: int = 0,
    persistent: bool = True,
    source: str = "mysql_audit_logs",
) -> DailyCloudUsage:
    return DailyCloudUsage(
        date_utc="2026-12-25",
        tokens_used=tokens,
        estimated_cost_usd=cost,
        request_count=count,
        persistent=persistent,
        source=source,  # type: ignore[arg-type]
    )


def test_config_fallback_chain_normalization_and_validation() -> None:
    cfg = Settings(
        _env_file=None,
        agentforge_cloud_fallback_chain=" OpenAI , anthropic , openai , gemini ",
    )
    assert cfg.cloud_fallback_providers == ["openai", "anthropic", "gemini"]
    assert cfg.agentforge_cloud_daily_token_limit == 200_000
    assert cfg.agentforge_cloud_daily_budget_usd == 2.0

    with pytest.raises(ValidationError):
        Settings(_env_file=None, agentforge_cloud_fallback_chain="openai,bad slug!")


def test_cost_estimation_and_budget_enforcement() -> None:
    assert estimate_prompt_tokens("", None) == 1
    assert estimate_prompt_tokens("abcd" * 10, None) == 10

    local_cost = estimate_cost_usd(
        model="nvidia/nemotron-3-nano-4b",
        is_local=True,
        prompt_tokens=1000,
        completion_tokens=500,
    )
    assert local_cost.estimated_cost_usd == 0.0
    assert local_cost.pricing_source == "local_zero_cost"

    known_cost = estimate_cost_usd(
        model="models/gemini-2.5-flash",
        is_local=False,
        prompt_tokens=1_000_000,
        completion_tokens=1_000_000,
    )
    assert known_cost.estimated_cost_usd == 2.8
    assert known_cost.pricing_source == "reference_default"

    unknown_cost = estimate_cost_usd(
        model="future-frontier-x",
        is_local=False,
        prompt_tokens=100_000,
        completion_tokens=0,
    )
    assert unknown_cost.estimated_cost_usd == 0.5
    assert unknown_cost.pricing_source == "unknown_model_conservative_estimate"

    with pytest.raises(AppError) as db_err:
        enforce_cloud_budget(
            usage=_usage(persistent=False, source="unavailable_db_error"),
            prompt_tokens_est=10,
            max_tokens=100,
            token_limit=10_000,
            budget_limit_usd=2.0,
            max_request_cost_usd=None,
            model="gpt-4.1-mini",
        )
    assert db_err.value.code == "budget_tracking_unavailable"
    assert db_err.value.status_code == 503

    with pytest.raises(AppError) as req_err:
        enforce_cloud_budget(
            usage=_usage(),
            prompt_tokens_est=500,
            max_tokens=1000,
            token_limit=100_000,
            budget_limit_usd=10.0,
            max_request_cost_usd=0.001,
            model="claude-sonnet-4-5",
        )
    assert req_err.value.code == "request_budget_exceeded"
    assert req_err.value.status_code == 429

    with pytest.raises(AppError) as tok_err:
        enforce_cloud_budget(
            usage=_usage(tokens=950),
            prompt_tokens_est=100,
            max_tokens=100,
            token_limit=1000,
            budget_limit_usd=10.0,
            max_request_cost_usd=None,
            model="gpt-4.1-mini",
        )
    assert tok_err.value.code == "daily_token_limit_exceeded"
    assert tok_err.value.status_code == 429

    with pytest.raises(AppError) as usd_err:
        enforce_cloud_budget(
            usage=_usage(cost=1.999),
            prompt_tokens_est=100,
            max_tokens=1000,
            token_limit=100_000,
            budget_limit_usd=2.0,
            max_request_cost_usd=None,
            model="claude-sonnet-4-5",
        )
    assert usd_err.value.code == "cloud_budget_exceeded"
    assert usd_err.value.status_code == 429


def test_routing_policy_blocks_unsafe_fallbacks() -> None:
    fake_key = "sk-" + "proj-" + ("a" * 24)
    demo = DemoAdapter()
    lms = LMStudioAdapter(base_url="http://127.0.0.1:1234/v1", default_model="local-m")
    openai = OpenAICloudAdapter(api_key_loader=lambda: fake_key, max_retries=0)
    anthropic = AnthropicCloudAdapter(api_key_loader=lambda: fake_key, max_retries=0)
    adapters: dict[str, ProviderAdapter] = {
        "demo": demo,
        "lm-studio": lms,
        "openai": openai,
        "anthropic": anthropic,
    }

    assert [
        a.slug
        for a in build_routing_candidates(
            primary_adapter=demo,
            adapters=adapters,
            requested_fallbacks=None,
            configured_fallbacks=["openai", "anthropic"],
        )
    ] == ["demo"]

    with pytest.raises(AppError) as local_fb:
        build_routing_candidates(
            primary_adapter=demo,
            adapters=adapters,
            requested_fallbacks=["openai"],
            configured_fallbacks=[],
        )
    assert local_fb.value.code == "invalid_fallback_provider"

    with pytest.raises(AppError) as demo_fb:
        build_routing_candidates(
            primary_adapter=openai,
            adapters=adapters,
            requested_fallbacks=["demo"],
            configured_fallbacks=[],
        )
    assert demo_fb.value.code == "invalid_fallback_provider"

    with pytest.raises(AppError) as unknown_fb:
        build_routing_candidates(
            primary_adapter=openai,
            adapters=adapters,
            requested_fallbacks=["nonexistent"],
            configured_fallbacks=[],
        )
    assert unknown_fb.value.code == "invalid_fallback_provider"

    cfg_chain = build_routing_candidates(
        primary_adapter=openai,
        adapters=adapters,
        requested_fallbacks=None,
        configured_fallbacks=["demo", "missing", "anthropic", "openai"],
    )
    assert [a.slug for a in cfg_chain] == ["openai", "anthropic"]

    assert (
        is_fallback_eligible(AppError(code="provider_timeout", message="t", status_code=504))
        is True
    )
    assert (
        is_fallback_eligible(AppError(code="provider_http_error", message="e", status_code=503))
        is True
    )
    assert (
        is_fallback_eligible(AppError(code="cloud_egress_denied", message="d", status_code=403))
        is False
    )
    assert (
        is_fallback_eligible(AppError(code="cloud_budget_exceeded", message="b", status_code=429))
        is False
    )


def test_gateway_fallback_routing_and_budget_status_endpoint() -> None:
    fake_key = "sk-" + "ant-" + ("r" * 24)
    audits: list[AuditLogRecord] = []

    def record_audit(rec: AuditLogRecord) -> bool:
        audits.append(rec)
        return True

    def failing_openai(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": {"message": "temporary outage"}})

    def ok_anthropic(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "claude-sonnet-4-5",
                "content": [{"type": "text", "text": "Fallback response"}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 100, "output_tokens": 50},
            },
        )

    def ok_gemini(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": {"message": "unused"}})

    settings = Settings(
        _env_file=None,
        agentforge_allow_cloud_egress=True,
        agentforge_cloud_daily_token_limit=50_000,
        agentforge_cloud_daily_budget_usd=1.5,
        agentforge_cloud_fallback_chain="anthropic",
    )
    gateway = ModelGatewayService(
        settings,
        adapters={
            "openai": OpenAICloudAdapter(
                api_key_loader=lambda: fake_key,
                max_retries=0,
                transport=httpx.MockTransport(failing_openai),
            ),
            "anthropic": AnthropicCloudAdapter(
                api_key_loader=lambda: fake_key,
                max_retries=0,
                transport=httpx.MockTransport(ok_anthropic),
            ),
            "gemini": GeminiCloudAdapter(
                api_key_loader=lambda: fake_key,
                max_retries=0,
                transport=httpx.MockTransport(ok_gemini),
            ),
        },
        audit_writer=record_audit,
        usage_reader=lambda: _usage(tokens=1000, cost=0.1, count=2),
    )

    result = asyncio.run(
        gateway.generate(
            GenerateRequest(
                provider_slug="openai",
                prompt="Summarize ADR-0007.",
                max_tokens=200,
            )
        )
    )
    assert result.provider_slug == "anthropic"
    assert result.routed_from == "openai"
    assert result.routing_attempt == 2
    assert result.fallback_reason is not None
    assert result.estimated_cost_usd == 0.00105
    assert result.pricing_source == "reference_default"
    assert len(audits) == 2
    assert audits[0].outcome == "error"
    assert audits[1].outcome == "ok"
    assert audits[1].details_json is not None
    assert audits[1].details_json["routed_from"] == "openai"

    exhausted_gateway = ModelGatewayService(
        settings,
        adapters={
            "openai": OpenAICloudAdapter(
                api_key_loader=lambda: fake_key,
                max_retries=0,
                transport=httpx.MockTransport(failing_openai),
            ),
        },
        audit_writer=record_audit,
        usage_reader=lambda: _usage(tokens=49_950, cost=0.5, count=5),
    )
    with pytest.raises(AppError) as bud_exc:
        asyncio.run(
            exhausted_gateway.generate(
                GenerateRequest(provider_slug="openai", prompt="Hi", max_tokens=200)
            )
        )
    assert bud_exc.value.code == "daily_token_limit_exceeded"
    assert audits[-1].outcome == "denied"

    client = TestClient(create_app(settings))
    status_res = client.get("/api/v1/models/budget-status")
    assert status_res.status_code == 200
    body = status_res.json()
    assert body["daily_token_limit"] == 50_000
    assert body["daily_budget_usd"] == 1.5
    assert body["cloud_fallback_providers"] == ["anthropic"]
    assert body["source"] == "unavailable_db_unconfigured"
    assert body["persistent"] is False


class _FakeScalarResult:
    def __init__(self, items: list[Any]) -> None:
        self._items = items

    def all(self) -> list[Any]:
        return list(self._items)


class _FakeSession:
    def __init__(self, items: list[Any] | None = None, raise_exc: Exception | None = None) -> None:
        self._items = list(items or [])
        self._raise_exc = raise_exc

    def scalars(self, _stmt: Any) -> _FakeScalarResult:
        if self._raise_exc is not None:
            raise self._raise_exc
        return _FakeScalarResult(self._items)


def test_read_daily_cloud_usage_branches() -> None:
    no_pw = Settings(_env_file=None, mysql_password="")
    unconf = read_daily_cloud_usage(no_pw, now=datetime(2026, 12, 25, 12, 0, tzinfo=UTC))
    assert unconf.source == "unavailable_db_unconfigured"
    assert unconf.persistent is False

    configured = Settings(_env_file=None, mysql_password="placeholder-test-val")

    def ok_factory() -> Generator[_FakeSession]:
        yield _FakeSession(
            items=[
                None,
                {"is_demo": True, "total_tokens": 999, "estimated_cost_usd": 1.0},
                {"is_local": True, "total_tokens": 888, "estimated_cost_usd": 1.0},
                {"provider_type": "lm_studio", "total_tokens": 777},
                {
                    "provider_type": "openai",
                    "is_demo": False,
                    "total_tokens": 1200,
                    "estimated_cost_usd": 0.0042,
                },
                {
                    "provider_type": "anthropic",
                    "is_demo": False,
                    "total_tokens": True,
                    "estimated_cost_usd": float("nan"),
                },
            ]
        )

    agg = read_daily_cloud_usage(
        configured,
        now=datetime(2026, 12, 25, 12, 0, tzinfo=UTC),
        session_factory=ok_factory,  # type: ignore[arg-type]
    )
    assert agg.source == "mysql_audit_logs"
    assert agg.persistent is True
    assert agg.request_count == 2
    assert agg.tokens_used == 1200
    assert agg.estimated_cost_usd == 0.0042

    def err_factory() -> Generator[_FakeSession]:
        yield _FakeSession(raise_exc=SQLAlchemyError("lost"))

    err = read_daily_cloud_usage(
        configured,
        now=datetime(2026, 12, 25, 12, 0, tzinfo=UTC),
        session_factory=err_factory,  # type: ignore[arg-type]
    )
    assert err.source == "unavailable_db_error"
    assert err.persistent is False
