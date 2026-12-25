"""Opt-in Anthropic Claude cloud adapter gated by AGENTFORGE_ALLOW_CLOUD_EGRESS."""

import time
from collections.abc import Callable
from typing import Any

import httpx

from agentforge_api.core.errors import AppError
from agentforge_api.modules.providers.adapters.base import (
    ModelDescriptor,
    ModelRequest,
    ModelResponse,
    ProviderHealth,
    ProviderHealthState,
    TokenUsage,
)
from agentforge_api.modules.providers.adapters.openai_compat import request_json_with_retries
from agentforge_api.modules.providers.security import (
    validate_env_var_name,
    validate_provider_url,
)

ANTHROPIC_API_BASE_URL = "https://api.anthropic.com/v1"
ANTHROPIC_ALLOWED_HOSTS: frozenset[str] = frozenset({"api.anthropic.com"})
ANTHROPIC_ENV_VAR = "ANTHROPIC_API_KEY"
ANTHROPIC_API_VERSION = "2023-06-01"
DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-4-5"


def _safe_non_negative_int(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(value, 0)


def build_anthropic_messages_body(request: ModelRequest) -> dict[str, Any]:
    """Build a bounded Anthropic Messages API request body."""
    body: dict[str, Any] = {
        "model": request.model,
        "max_tokens": request.max_tokens,
        "temperature": request.temperature,
        "messages": [{"role": "user", "content": request.prompt}],
    }
    if request.system_prompt and request.system_prompt.strip():
        body["system"] = request.system_prompt.strip()
    return body


def parse_anthropic_models_payload(payload: object) -> list[ModelDescriptor]:
    """Normalize Anthropic /v1/models response into ModelDescriptor entries."""
    if not isinstance(payload, dict):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Anthropic models response must be a JSON object.",
        )
    raw_data = payload.get("data")
    if not isinstance(raw_data, list):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Anthropic models response did not contain a valid data list.",
        )
    descriptors: list[ModelDescriptor] = []
    for item in raw_data:
        if not isinstance(item, dict):
            continue
        model_id = item.get("id")
        if isinstance(model_id, str) and model_id.strip():
            descriptors.append(ModelDescriptor(id=model_id.strip(), owned_by="anthropic"))
    return descriptors


def parse_anthropic_message_payload(
    payload: object,
    *,
    fallback_model: str,
    latency_ms: int,
) -> ModelResponse:
    """Normalize Anthropic /v1/messages response into a ModelResponse."""
    if not isinstance(payload, dict):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Anthropic message response must be a JSON object.",
        )
    raw_content = payload.get("content")
    if not isinstance(raw_content, list):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Anthropic message response did not contain a valid content list.",
        )

    parts = [
        block["text"]
        for block in raw_content
        if isinstance(block, dict)
        and block.get("type") == "text"
        and isinstance(block.get("text"), str)
    ]
    text_content = "".join(parts)

    raw_usage = payload.get("usage")
    prompt_tokens = 0
    completion_tokens = 0
    if isinstance(raw_usage, dict):
        prompt_tokens = _safe_non_negative_int(raw_usage.get("input_tokens"))
        completion_tokens = _safe_non_negative_int(raw_usage.get("output_tokens"))

    raw_model = payload.get("model")
    model_name = (
        raw_model.strip() if isinstance(raw_model, str) and raw_model.strip() else fallback_model
    )
    raw_stop = payload.get("stop_reason")
    finish_reason = (
        raw_stop.strip() if isinstance(raw_stop, str) and raw_stop.strip() else "end_turn"
    )

    return ModelResponse(
        content=text_content,
        model=model_name,
        provider_type="anthropic",
        is_demo=False,
        usage=TokenUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
        ),
        latency_ms=latency_ms,
        finish_reason=finish_reason,
    )


class AnthropicCloudAdapter:
    """Opt-in cloud adapter targeting the allowlisted Anthropic HTTPS endpoint."""

    slug = "anthropic"
    display_name = "Anthropic Claude (Opt-in)"
    provider_type = "anthropic"
    api_key_env_var = ANTHROPIC_ENV_VAR
    is_local = False
    is_demo = False

    def __init__(
        self,
        *,
        api_key_loader: Callable[[], str | None],
        default_model: str = DEFAULT_ANTHROPIC_MODEL,
        max_retries: int = 1,
        retry_backoff_seconds: float = 0.2,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        validate_env_var_name(self.api_key_env_var)
        self._base_url = validate_provider_url(
            ANTHROPIC_API_BASE_URL,
            is_local=False,
            allowed_hosts=ANTHROPIC_ALLOWED_HOSTS,
        )
        self._default_model = default_model.strip() or DEFAULT_ANTHROPIC_MODEL
        self._api_key_loader = api_key_loader
        self._max_retries = max_retries
        self._retry_backoff_seconds = retry_backoff_seconds
        self._transport = transport

    @property
    def default_model(self) -> str:
        return self._default_model

    @property
    def base_url(self) -> str:
        return self._base_url

    def _auth_headers(self) -> dict[str, str]:
        credential = self._api_key_loader()
        if not credential:
            raise AppError(
                code="provider_key_missing",
                status_code=400,
                message=f"Set {self.api_key_env_var} in the runtime environment to use Anthropic.",
            )
        return {
            "x-api-key": credential,
            "anthropic-version": ANTHROPIC_API_VERSION,
        }

    async def check_connection(self, timeout_seconds: float) -> ProviderHealth:
        started = time.perf_counter()
        try:
            models = await self.list_models(timeout_seconds)
            latency_ms = int(round((time.perf_counter() - started) * 1000))
            return ProviderHealth(
                provider_slug=self.slug,
                provider_type=self.provider_type,
                status="ok",
                is_local=False,
                is_demo=False,
                latency_ms=latency_ms,
                message=f"Connected to Anthropic ({len(models)} model(s) visible).",
            )
        except AppError as exc:
            latency_ms = int(round((time.perf_counter() - started) * 1000))
            state: ProviderHealthState = (
                "unreachable"
                if exc.code in {"provider_unreachable", "provider_timeout"}
                else "error"
            )
            return ProviderHealth(
                provider_slug=self.slug,
                provider_type=self.provider_type,
                status=state,
                is_local=False,
                is_demo=False,
                latency_ms=latency_ms,
                message=exc.message,
            )

    async def list_models(self, timeout_seconds: float) -> list[ModelDescriptor]:
        payload, _ = await request_json_with_retries(
            method="GET",
            url=f"{self._base_url}/models",
            provider_type=self.provider_type,
            timeout_seconds=timeout_seconds,
            max_retries=self._max_retries,
            retry_backoff_seconds=self._retry_backoff_seconds,
            headers=self._auth_headers(),
            transport=self._transport,
        )
        return parse_anthropic_models_payload(payload)

    async def generate(self, request: ModelRequest) -> ModelResponse:
        payload, latency_ms = await request_json_with_retries(
            method="POST",
            url=f"{self._base_url}/messages",
            provider_type=self.provider_type,
            timeout_seconds=request.timeout_seconds,
            max_retries=self._max_retries,
            retry_backoff_seconds=self._retry_backoff_seconds,
            headers=self._auth_headers(),
            json_body=build_anthropic_messages_body(request),
            transport=self._transport,
        )
        return parse_anthropic_message_payload(
            payload,
            fallback_model=request.model,
            latency_ms=latency_ms,
        )
