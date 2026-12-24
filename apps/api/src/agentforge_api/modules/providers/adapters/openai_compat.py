"""Shared HTTP client and response parsers for OpenAI-compatible provider APIs."""

import asyncio
import time
from collections.abc import Mapping

import httpx

from agentforge_api.core.errors import AppError
from agentforge_api.core.redaction import redact_text
from agentforge_api.modules.providers.adapters.base import (
    ModelDescriptor,
    ModelRequest,
    ModelResponse,
    TokenUsage,
)

RETRYABLE_STATUS_CODES: frozenset[int] = frozenset({429, 500, 502, 503, 504})


def _safe_non_negative_int(value: object) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return 0


def parse_models_payload(data: object) -> list[ModelDescriptor]:
    """Extract normalized model descriptors from an OpenAI-compatible /models response."""
    if not isinstance(data, Mapping):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Provider returned a non-object models payload.",
        )
    items = data.get("data")
    if not isinstance(items, list):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Provider models payload is missing a data list.",
        )
    descriptors: list[ModelDescriptor] = []
    for item in items:
        if not isinstance(item, Mapping):
            continue
        model_id = item.get("id")
        if not isinstance(model_id, str) or not model_id.strip():
            continue
        owned_by = item.get("owned_by")
        descriptors.append(
            ModelDescriptor(
                id=model_id.strip(),
                owned_by=owned_by if isinstance(owned_by, str) else None,
            )
        )
    return descriptors


def parse_chat_completion_payload(
    data: object,
    *,
    fallback_model: str,
    provider_type: str,
    latency_ms: int,
) -> ModelResponse:
    """Extract a normalized ModelResponse from /chat/completions JSON."""
    if not isinstance(data, Mapping):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Provider returned a non-object completion payload.",
        )
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices:
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Provider completion payload contained no choices.",
        )
    first = choices[0]
    if not isinstance(first, Mapping):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Provider completion choice has an unexpected shape.",
        )
    message = first.get("message")
    if not isinstance(message, Mapping) or not isinstance(message.get("content"), str):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Provider completion choice is missing text content.",
        )

    usage_raw = data.get("usage")
    prompt_tokens = 0
    completion_tokens = 0
    total_tokens = 0
    if isinstance(usage_raw, Mapping):
        prompt_tokens = _safe_non_negative_int(usage_raw.get("prompt_tokens"))
        completion_tokens = _safe_non_negative_int(usage_raw.get("completion_tokens"))
        total_raw = usage_raw.get("total_tokens")
        total_tokens = (
            _safe_non_negative_int(total_raw)
            if total_raw is not None
            else prompt_tokens + completion_tokens
        )

    model_name = data.get("model")
    resolved_model = model_name if isinstance(model_name, str) and model_name else fallback_model
    finish = first.get("finish_reason")
    finish_reason = finish if isinstance(finish, str) and finish else "stop"

    return ModelResponse(
        content=message["content"],
        model=resolved_model,
        provider_type=provider_type,
        is_demo=False,
        usage=TokenUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
        ),
        latency_ms=latency_ms,
        finish_reason=finish_reason,
    )


def build_chat_body(request: ModelRequest) -> dict[str, object]:
    """Construct a bounded OpenAI-compatible chat completions request body."""
    messages: list[dict[str, str]] = []
    if request.system_prompt and request.system_prompt.strip():
        messages.append({"role": "system", "content": request.system_prompt.strip()})
    messages.append({"role": "user", "content": request.prompt})
    return {
        "model": request.model,
        "messages": messages,
        "max_tokens": request.max_tokens,
        "temperature": request.temperature,
    }


async def request_json_with_retries(
    *,
    method: str,
    url: str,
    provider_type: str,
    timeout_seconds: float,
    max_retries: int,
    retry_backoff_seconds: float,
    headers: Mapping[str, str] | None = None,
    json_body: Mapping[str, object] | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> tuple[object, int]:
    """Issue a redirect-disabled HTTPX request with bounded transient retries."""
    started = time.perf_counter()
    timeout = httpx.Timeout(timeout_seconds)
    async with httpx.AsyncClient(
        timeout=timeout,
        follow_redirects=False,
        transport=transport,
    ) as client:
        for attempt in range(max_retries + 1):
            try:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=json_body,
                )
            except httpx.TimeoutException as exc:
                if attempt < max_retries:
                    await asyncio.sleep(retry_backoff_seconds * (attempt + 1))
                    continue
                raise AppError(
                    code="provider_timeout",
                    status_code=504,
                    message=f"Provider '{provider_type}' timed out after {timeout_seconds}s.",
                ) from exc
            except httpx.TransportError as exc:
                if attempt < max_retries:
                    await asyncio.sleep(retry_backoff_seconds * (attempt + 1))
                    continue
                raise AppError(
                    code="provider_unreachable",
                    status_code=503,
                    message=f"Provider '{provider_type}' is unreachable.",
                ) from exc

            if response.status_code in RETRYABLE_STATUS_CODES and attempt < max_retries:
                await asyncio.sleep(retry_backoff_seconds * (attempt + 1))
                continue

            if response.is_error or response.is_redirect:
                detail = redact_text(response.text[:300])
                raise AppError(
                    code="provider_http_error",
                    status_code=502,
                    message=f"Provider '{provider_type}' returned HTTP {response.status_code}.",
                    details={"provider": provider_type, "upstream_detail": detail},
                )

            try:
                payload: object = response.json()
            except ValueError as exc:
                raise AppError(
                    code="provider_invalid_response",
                    status_code=502,
                    message=f"Provider '{provider_type}' returned invalid JSON.",
                ) from exc

            latency_ms = int(round((time.perf_counter() - started) * 1000))
            return payload, latency_ms

    raise AppError(
        code="provider_unreachable",
        status_code=503,
        message=f"Provider '{provider_type}' exhausted retry attempts.",
    )
