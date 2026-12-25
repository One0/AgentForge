"""Model Gateway orchestration service enforcing egress policy and redacted auditing."""

import logging
from collections.abc import Callable, Mapping
from typing import Any

from sqlalchemy.exc import SQLAlchemyError

from agentforge_api.core.config import Settings
from agentforge_api.core.database import get_db_session
from agentforge_api.core.errors import AppError
from agentforge_api.core.logging import correlation_id_var
from agentforge_api.modules.audit.models import AuditLogRecord, build_audit_log
from agentforge_api.modules.providers.adapters.anthropic_cloud import (
    ANTHROPIC_ENV_VAR,
    AnthropicCloudAdapter,
)
from agentforge_api.modules.providers.adapters.base import (
    ModelRequest,
    ProviderAdapter,
)
from agentforge_api.modules.providers.adapters.demo import DemoAdapter
from agentforge_api.modules.providers.adapters.gemini_cloud import (
    GEMINI_ENV_VAR,
    GeminiCloudAdapter,
)
from agentforge_api.modules.providers.adapters.lm_studio import LMStudioAdapter
from agentforge_api.modules.providers.adapters.openai_cloud import (
    OPENAI_ENV_VAR,
    OpenAICloudAdapter,
)
from agentforge_api.modules.providers.budgets import (
    PRICING_REFERENCE_NOTE,
    DailyCloudUsage,
    enforce_cloud_budget,
    estimate_cost_usd,
    estimate_prompt_tokens,
)
from agentforge_api.modules.providers.outbound_guard import enforce_outbound_secret_guard
from agentforge_api.modules.providers.routing import (
    build_routing_candidates,
    is_fallback_eligible,
)
from agentforge_api.modules.providers.schemas import (
    BudgetStatusResponse,
    GenerateRequest,
    GenerateResponse,
    ModelDescriptorResponse,
    ModelListResponse,
    ProviderInfoResponse,
    ProviderListResponse,
    ProviderTestResponse,
    TokenUsageResponse,
)
from agentforge_api.modules.providers.security import resolve_allowed_api_key
from agentforge_api.modules.providers.usage_repository import (
    DailyUsageReader,
    read_daily_cloud_usage,
)

logger = logging.getLogger("agentforge_api.model_gateway")

AuditWriter = Callable[[AuditLogRecord], bool]


def persist_audit_log(settings: Settings, record: AuditLogRecord) -> bool:
    """Persist an audit record when DB credentials are configured; return honest status."""
    if not settings.mysql_password.get_secret_value().strip():
        return False
    session_gen = get_db_session()
    session = next(session_gen)
    try:
        session.add(record)
        session.commit()
        return True
    except SQLAlchemyError:
        session.rollback()
        logger.warning(
            "Failed to persist audit log entry to MySQL",
            extra={"extra_fields": {"event_type": record.event_type}},
        )
        return False
    finally:
        session_gen.close()


def build_default_adapters(settings: Settings) -> dict[str, ProviderAdapter]:
    """Instantiate default adapters per ADR-0006 and ADR-0007."""
    demo = DemoAdapter()
    lm_studio = LMStudioAdapter(
        base_url=settings.lm_studio_base_url,
        default_model=settings.lm_studio_default_model,
    )
    openai_cloud = OpenAICloudAdapter(
        api_key_loader=lambda: resolve_allowed_api_key(OPENAI_ENV_VAR, settings),
    )
    anthropic_cloud = AnthropicCloudAdapter(
        api_key_loader=lambda: resolve_allowed_api_key(ANTHROPIC_ENV_VAR, settings),
    )
    gemini_cloud = GeminiCloudAdapter(
        api_key_loader=lambda: resolve_allowed_api_key(GEMINI_ENV_VAR, settings),
    )
    return {
        demo.slug: demo,
        lm_studio.slug: lm_studio,
        openai_cloud.slug: openai_cloud,
        anthropic_cloud.slug: anthropic_cloud,
        gemini_cloud.slug: gemini_cloud,
    }


class ModelGatewayService:
    """Single policy-enforcing entry point for provider probes, discovery, and inference."""

    def __init__(
        self,
        settings: Settings,
        *,
        adapters: Mapping[str, ProviderAdapter] | None = None,
        audit_writer: AuditWriter | None = None,
        usage_reader: DailyUsageReader | None = None,
    ) -> None:
        self._settings = settings
        self._adapters: dict[str, ProviderAdapter] = (
            dict(adapters) if adapters is not None else build_default_adapters(settings)
        )
        self._audit_writer: AuditWriter = audit_writer or (
            lambda record: persist_audit_log(self._settings, record)
        )
        self._usage_reader: DailyUsageReader = usage_reader or (
            lambda: read_daily_cloud_usage(self._settings)
        )

    def _get_adapter(self, slug: str) -> ProviderAdapter:
        adapter = self._adapters.get(slug.strip().lower())
        if adapter is None:
            raise AppError(
                code="provider_not_found",
                status_code=404,
                message=f"Unknown provider '{slug}'.",
            )
        return adapter

    def _record_audit(
        self,
        *,
        event_type: str,
        resource_id: str,
        outcome: str,
        details: Mapping[str, Any],
    ) -> bool:
        record = build_audit_log(
            event_type=event_type,
            actor_type="user",
            actor_id="local-owner",
            resource_type="provider",
            resource_id=resource_id,
            outcome=outcome,
            correlation_id=correlation_id_var.get(),
            details=details,
        )
        logger.info(
            "Model Gateway audit event",
            extra={
                "extra_fields": {
                    "event_type": event_type,
                    "provider_slug": resource_id,
                    "outcome": outcome,
                    **(record.details_json or {}),
                }
            },
        )
        return self._audit_writer(record)

    def _enforce_egress_policy(self, adapter: ProviderAdapter, *, event_type: str) -> None:
        if not adapter.is_local and not self._settings.agentforge_allow_cloud_egress:
            self._record_audit(
                event_type=event_type,
                resource_id=adapter.slug,
                outcome="denied",
                details={"reason": "cloud_egress_disabled", "provider_type": adapter.provider_type},
            )
            raise AppError(
                code="cloud_egress_denied",
                status_code=403,
                message=(
                    "Cloud egress is disabled by default. "
                    "Set AGENTFORGE_ALLOW_CLOUD_EGRESS=true to allow external provider calls."
                ),
            )

    def _is_key_configured(self, adapter: ProviderAdapter) -> bool:
        if adapter.api_key_env_var is None:
            return True
        return resolve_allowed_api_key(adapter.api_key_env_var, self._settings) is not None

    def list_providers(self) -> ProviderListResponse:
        items = [
            ProviderInfoResponse(
                slug=adapter.slug,
                display_name=adapter.display_name,
                provider_type=adapter.provider_type,
                base_url=adapter.base_url,
                default_model=adapter.default_model,
                is_local=adapter.is_local,
                is_demo=adapter.is_demo,
                egress_blocked=(
                    not adapter.is_local and not self._settings.agentforge_allow_cloud_egress
                ),
                api_key_env_var=adapter.api_key_env_var,
                key_configured=self._is_key_configured(adapter),
            )
            for adapter in self._adapters.values()
        ]
        return ProviderListResponse(
            cloud_egress_allowed=self._settings.agentforge_allow_cloud_egress,
            providers=items,
            correlation_id=correlation_id_var.get(),
        )

    async def test_provider(
        self, slug: str, *, timeout_seconds: float = 10.0
    ) -> ProviderTestResponse:
        adapter = self._get_adapter(slug)
        self._enforce_egress_policy(adapter, event_type="model_gateway.provider_tested")
        health = await adapter.check_connection(timeout_seconds)
        audit_persisted = self._record_audit(
            event_type="model_gateway.provider_tested",
            resource_id=adapter.slug,
            outcome=health.status,
            details={
                "provider_type": adapter.provider_type,
                "is_demo": health.is_demo,
                "latency_ms": health.latency_ms,
            },
        )
        return ProviderTestResponse(
            provider_slug=health.provider_slug,
            provider_type=health.provider_type,
            status=health.status,
            is_local=health.is_local,
            is_demo=health.is_demo,
            latency_ms=health.latency_ms,
            message=health.message,
            audit_persisted=audit_persisted,
            correlation_id=correlation_id_var.get(),
        )

    async def list_models(self, slug: str, *, timeout_seconds: float = 10.0) -> ModelListResponse:
        adapter = self._get_adapter(slug)
        self._enforce_egress_policy(adapter, event_type="model_gateway.models_listed")
        models = await adapter.list_models(timeout_seconds)
        audit_persisted = self._record_audit(
            event_type="model_gateway.models_listed",
            resource_id=adapter.slug,
            outcome="ok",
            details={
                "provider_type": adapter.provider_type,
                "is_demo": adapter.is_demo,
                "model_count": len(models),
            },
        )
        return ModelListResponse(
            provider_slug=adapter.slug,
            models=[ModelDescriptorResponse(id=m.id, owned_by=m.owned_by) for m in models],
            audit_persisted=audit_persisted,
            correlation_id=correlation_id_var.get(),
        )

    def get_budget_status(self) -> BudgetStatusResponse:
        usage = self._usage_reader()
        token_limit = self._settings.agentforge_cloud_daily_token_limit
        budget_limit = self._settings.agentforge_cloud_daily_budget_usd
        return BudgetStatusResponse(
            date_utc=usage.date_utc,
            tokens_used=usage.tokens_used,
            daily_token_limit=token_limit,
            tokens_remaining=max(token_limit - usage.tokens_used, 0),
            estimated_cost_usd=usage.estimated_cost_usd,
            daily_budget_usd=budget_limit,
            budget_remaining_usd=round(max(budget_limit - usage.estimated_cost_usd, 0.0), 6),
            request_count=usage.request_count,
            persistent=usage.persistent,
            source=usage.source,
            cloud_fallback_providers=self._settings.cloud_fallback_providers,
            pricing_note=PRICING_REFERENCE_NOTE,
            correlation_id=correlation_id_var.get(),
        )

    async def generate(self, payload: GenerateRequest) -> GenerateResponse:
        primary_adapter = self._get_adapter(payload.provider_slug)
        candidates = build_routing_candidates(
            primary_adapter=primary_adapter,
            adapters=self._adapters,
            requested_fallbacks=payload.fallback_providers,
            configured_fallbacks=self._settings.cloud_fallback_providers,
        )

        prompt_text = payload.prompt.strip()
        daily_usage: DailyCloudUsage | None = None
        routed_from: str | None = None
        fallback_reason: str | None = None

        for attempt_index, adapter in enumerate(candidates, start=1):
            self._enforce_egress_policy(adapter, event_type="model_gateway.generate")
            model_name = (
                (payload.model or adapter.default_model)
                if attempt_index == 1
                else adapter.default_model
            )

            if not adapter.is_local:
                try:
                    enforce_outbound_secret_guard(
                        prompt_text,
                        payload.system_prompt or "",
                        enabled=self._settings.agentforge_outbound_secret_guard,
                    )
                except AppError as exc:
                    raw_rules = exc.details.get("matched_rules") if exc.details else None
                    matched_rules = list(raw_rules) if isinstance(raw_rules, list) else []
                    self._record_audit(
                        event_type="model_gateway.generate",
                        resource_id=adapter.slug,
                        outcome="denied",
                        details={
                            "provider_type": adapter.provider_type,
                            "is_local": adapter.is_local,
                            "model": model_name,
                            "reason": exc.code,
                            "matched_rules": matched_rules,
                            "routing_attempt": attempt_index,
                            "routed_from": routed_from,
                        },
                    )
                    raise

                if daily_usage is None:
                    daily_usage = self._usage_reader()
                prompt_tokens_est = estimate_prompt_tokens(prompt_text, payload.system_prompt)
                try:
                    enforce_cloud_budget(
                        usage=daily_usage,
                        prompt_tokens_est=prompt_tokens_est,
                        max_tokens=payload.max_tokens,
                        token_limit=self._settings.agentforge_cloud_daily_token_limit,
                        budget_limit_usd=self._settings.agentforge_cloud_daily_budget_usd,
                        max_request_cost_usd=payload.max_estimated_cost_usd,
                        model=model_name,
                    )
                except AppError as exc:
                    self._record_audit(
                        event_type="model_gateway.generate",
                        resource_id=adapter.slug,
                        outcome="denied",
                        details={
                            "provider_type": adapter.provider_type,
                            "is_local": adapter.is_local,
                            "model": model_name,
                            "reason": exc.code,
                            "routing_attempt": attempt_index,
                            "routed_from": routed_from,
                        },
                    )
                    raise

            request = ModelRequest(
                model=model_name,
                prompt=prompt_text,
                system_prompt=payload.system_prompt,
                max_tokens=payload.max_tokens,
                temperature=payload.temperature,
                timeout_seconds=payload.timeout_seconds,
            )
            try:
                result = await adapter.generate(request)
            except AppError as exc:
                self._record_audit(
                    event_type="model_gateway.generate",
                    resource_id=adapter.slug,
                    outcome="error",
                    details={
                        "provider_type": adapter.provider_type,
                        "is_local": adapter.is_local,
                        "model": model_name,
                        "error_code": exc.code,
                        "routing_attempt": attempt_index,
                        "routed_from": routed_from,
                        "fallback_reason": fallback_reason,
                    },
                )
                if attempt_index < len(candidates) and is_fallback_eligible(exc):
                    routed_from = primary_adapter.slug
                    fallback_reason = exc.code
                    continue
                raise

            cost = estimate_cost_usd(
                model=result.model,
                is_local=adapter.is_local,
                prompt_tokens=result.usage.prompt_tokens,
                completion_tokens=result.usage.completion_tokens,
            )
            audit_persisted = self._record_audit(
                event_type="model_gateway.generate",
                resource_id=adapter.slug,
                outcome="ok",
                details={
                    "provider_type": adapter.provider_type,
                    "is_local": adapter.is_local,
                    "model": result.model,
                    "is_demo": result.is_demo,
                    "prompt_tokens": result.usage.prompt_tokens,
                    "completion_tokens": result.usage.completion_tokens,
                    "total_tokens": result.usage.total_tokens,
                    "max_tokens": payload.max_tokens,
                    "latency_ms": result.latency_ms,
                    "estimated_cost_usd": cost.estimated_cost_usd,
                    "pricing_source": cost.pricing_source,
                    "routing_attempt": attempt_index,
                    "routed_from": routed_from,
                    "fallback_reason": fallback_reason,
                },
            )
            return GenerateResponse(
                provider_slug=adapter.slug,
                provider_type=result.provider_type,
                model=result.model,
                is_demo=result.is_demo,
                content=result.content,
                usage=TokenUsageResponse(
                    prompt_tokens=result.usage.prompt_tokens,
                    completion_tokens=result.usage.completion_tokens,
                    total_tokens=result.usage.total_tokens,
                ),
                latency_ms=result.latency_ms,
                finish_reason=result.finish_reason,
                estimated_cost_usd=cost.estimated_cost_usd,
                pricing_source=cost.pricing_source,
                routing_attempt=attempt_index,
                routed_from=routed_from,
                fallback_reason=fallback_reason,
                audit_persisted=audit_persisted,
                correlation_id=correlation_id_var.get(),
            )

        raise AppError(
            code="provider_routing_exhausted",
            status_code=503,
            message="All configured model provider candidates failed.",
        )
