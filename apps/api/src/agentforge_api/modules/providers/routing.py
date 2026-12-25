"""Policy-gated cloud fallback routing helpers (ADR-0007, T-11)."""

from collections.abc import Mapping, Sequence

from agentforge_api.core.errors import AppError
from agentforge_api.modules.providers.adapters.base import ProviderAdapter

NON_RETRYABLE_ERROR_CODES: frozenset[str] = frozenset(
    {
        "budget_tracking_unavailable",
        "cloud_budget_exceeded",
        "cloud_egress_denied",
        "daily_token_limit_exceeded",
        "invalid_fallback_provider",
        "invalid_model_name",
        "invalid_provider_url",
        "outbound_secret_detected",
        "provider_key_missing",
        "provider_not_found",
        "request_budget_exceeded",
        "ssrf_blocked",
    }
)

RETRYABLE_FALLBACK_ERROR_CODES: frozenset[str] = frozenset(
    {
        "provider_rate_limited",
        "provider_timeout",
        "provider_unreachable",
        "provider_upstream_error",
    }
)

RETRYABLE_FALLBACK_STATUS_CODES: frozenset[int] = frozenset({429, 502, 503, 504})


def is_fallback_eligible(exc: AppError) -> bool:
    """Allow fallback only on transient upstream errors, never policy/security/budget denials."""
    if exc.code in NON_RETRYABLE_ERROR_CODES:
        return False
    return (
        exc.code in RETRYABLE_FALLBACK_ERROR_CODES
        or exc.status_code in RETRYABLE_FALLBACK_STATUS_CODES
    )


def build_routing_candidates(
    *,
    primary_adapter: ProviderAdapter,
    adapters: Mapping[str, ProviderAdapter],
    requested_fallbacks: Sequence[str] | None,
    configured_fallbacks: Sequence[str],
) -> list[ProviderAdapter]:
    """Build ordered provider candidates without crossing local/demo -> cloud silently."""
    candidates: list[ProviderAdapter] = [primary_adapter]
    if primary_adapter.is_local:
        if requested_fallbacks:
            raise AppError(
                code="invalid_fallback_provider",
                status_code=400,
                message="Fallback providers cannot be attached to local or demo primary adapters.",
            )
        return candidates

    seen: set[str] = {primary_adapter.slug}
    explicit = requested_fallbacks is not None
    raw_chain = requested_fallbacks if requested_fallbacks is not None else configured_fallbacks

    for raw_slug in raw_chain:
        slug = raw_slug.strip().lower()
        if not slug or slug in seen:
            continue
        adapter = adapters.get(slug)
        if adapter is None:
            if explicit:
                raise AppError(
                    code="invalid_fallback_provider",
                    status_code=400,
                    message=f"Unknown fallback provider '{slug}'.",
                )
            continue
        if adapter.is_local or adapter.is_demo:
            if explicit:
                raise AppError(
                    code="invalid_fallback_provider",
                    status_code=400,
                    message=(
                        f"Fallback provider '{slug}' must be a cloud adapter "
                        "(cannot fall back silently to local or demo)."
                    ),
                )
            continue
        seen.add(slug)
        candidates.append(adapter)

    return candidates
