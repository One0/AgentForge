"""Token estimation, approximate reference pricing, and fail-closed budget guards."""

import math
from dataclasses import dataclass
from typing import Literal

from agentforge_api.core.errors import AppError

PricingSource = Literal[
    "local_zero_cost",
    "reference_default",
    "unknown_model_conservative_estimate",
]
UsageSource = Literal[
    "mysql_audit_logs",
    "unavailable_db_unconfigured",
    "unavailable_db_error",
]

PRICING_REFERENCE_NOTE = (
    "Estimated costs use approximate configurable reference rates (USD per 1M tokens) "
    "and may differ from live vendor billing."
)


@dataclass(frozen=True, slots=True)
class ModelPricing:
    input_per_1m_usd: float
    output_per_1m_usd: float


DEFAULT_MODEL_PRICING: dict[str, ModelPricing] = {
    "gpt-4.1-mini": ModelPricing(input_per_1m_usd=0.40, output_per_1m_usd=1.60),
    "gpt-4.1": ModelPricing(input_per_1m_usd=2.00, output_per_1m_usd=8.00),
    "claude-sonnet-4-5": ModelPricing(input_per_1m_usd=3.00, output_per_1m_usd=15.00),
    "claude-3-5-haiku": ModelPricing(input_per_1m_usd=0.80, output_per_1m_usd=4.00),
    "gemini-2.5-flash": ModelPricing(input_per_1m_usd=0.30, output_per_1m_usd=2.50),
    "gemini-2.5-pro": ModelPricing(input_per_1m_usd=1.25, output_per_1m_usd=10.00),
}

UNKNOWN_CLOUD_MODEL_PRICING = ModelPricing(input_per_1m_usd=5.00, output_per_1m_usd=15.00)


@dataclass(frozen=True, slots=True)
class CostEstimate:
    estimated_cost_usd: float
    pricing_source: PricingSource


@dataclass(frozen=True, slots=True)
class DailyCloudUsage:
    date_utc: str
    tokens_used: int
    estimated_cost_usd: float
    request_count: int
    persistent: bool
    source: UsageSource


def estimate_prompt_tokens(prompt: str, system_prompt: str | None) -> int:
    """Estimate input token count conservatively using ~4 characters per token."""
    combined = f"{system_prompt or ''}\n{prompt}".strip()
    if not combined:
        return 1
    return max(1, (len(combined) + 3) // 4)


def estimate_cost_usd(
    *,
    model: str,
    is_local: bool,
    prompt_tokens: int,
    completion_tokens: int,
) -> CostEstimate:
    """Compute an approximate USD cost estimate for a model call."""
    if is_local:
        return CostEstimate(estimated_cost_usd=0.0, pricing_source="local_zero_cost")

    normalized = model.strip().lower().removeprefix("models/")
    pricing = DEFAULT_MODEL_PRICING.get(normalized)
    if pricing is not None:
        source: PricingSource = "reference_default"
    else:
        pricing = UNKNOWN_CLOUD_MODEL_PRICING
        source = "unknown_model_conservative_estimate"

    safe_in = max(prompt_tokens, 0)
    safe_out = max(completion_tokens, 0)
    raw_cost = (safe_in / 1_000_000.0) * pricing.input_per_1m_usd + (
        safe_out / 1_000_000.0
    ) * pricing.output_per_1m_usd
    if not math.isfinite(raw_cost):
        return CostEstimate(estimated_cost_usd=0.0, pricing_source=source)
    return CostEstimate(estimated_cost_usd=round(raw_cost, 6), pricing_source=source)


def enforce_cloud_budget(
    *,
    usage: DailyCloudUsage,
    prompt_tokens_est: int,
    max_tokens: int,
    token_limit: int,
    budget_limit_usd: float,
    max_request_cost_usd: float | None,
    model: str,
) -> CostEstimate:
    """Fail closed if DB spend tracking errored or projected usage exceeds configured limits."""
    if usage.source == "unavailable_db_error":
        raise AppError(
            code="budget_tracking_unavailable",
            status_code=503,
            message=(
                "Cloud budget tracking database is unavailable; cloud call blocked fail-closed."
            ),
            details={"date_utc": usage.date_utc},
        )

    worst_case = estimate_cost_usd(
        model=model,
        is_local=False,
        prompt_tokens=prompt_tokens_est,
        completion_tokens=max_tokens,
    )
    projected_tokens = max(prompt_tokens_est, 0) + max(max_tokens, 0)

    if max_request_cost_usd is not None and worst_case.estimated_cost_usd > max_request_cost_usd:
        raise AppError(
            code="request_budget_exceeded",
            status_code=429,
            message=(
                "Estimated worst-case request cost exceeds max_estimated_cost_usd for this call."
            ),
            details={
                "model": model,
                "estimated_cost_usd": worst_case.estimated_cost_usd,
                "max_estimated_cost_usd": max_request_cost_usd,
                "pricing_source": worst_case.pricing_source,
            },
        )

    if usage.tokens_used + projected_tokens > token_limit:
        raise AppError(
            code="daily_token_limit_exceeded",
            status_code=429,
            message="Projected token usage would exceed the configured daily UTC token limit.",
            details={
                "date_utc": usage.date_utc,
                "tokens_used": usage.tokens_used,
                "projected_tokens": projected_tokens,
                "daily_token_limit": token_limit,
            },
        )

    projected_total_cost = round(usage.estimated_cost_usd + worst_case.estimated_cost_usd, 6)
    if projected_total_cost > budget_limit_usd:
        raise AppError(
            code="cloud_budget_exceeded",
            status_code=429,
            message="Projected spend would exceed the configured daily UTC cloud budget.",
            details={
                "date_utc": usage.date_utc,
                "estimated_cost_used_usd": usage.estimated_cost_usd,
                "projected_request_cost_usd": worst_case.estimated_cost_usd,
                "daily_budget_usd": budget_limit_usd,
                "pricing_source": worst_case.pricing_source,
            },
        )

    return worst_case
