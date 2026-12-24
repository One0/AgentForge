"""Local-first LMStudioAdapter targeting OpenAI-compatible loopback endpoints."""

import time

import httpx

from agentforge_api.core.errors import AppError
from agentforge_api.modules.providers.adapters.base import (
    ModelDescriptor,
    ModelRequest,
    ModelResponse,
    ProviderHealth,
    ProviderHealthState,
)
from agentforge_api.modules.providers.adapters.openai_compat import (
    build_chat_body,
    parse_chat_completion_payload,
    parse_models_payload,
    request_json_with_retries,
)
from agentforge_api.modules.providers.security import validate_provider_url


class LMStudioAdapter:
    """Adapter for a local LM Studio server (default http://127.0.0.1:1234/v1)."""

    slug = "lm-studio"
    display_name = "LM Studio (Local)"
    provider_type = "lm_studio"
    api_key_env_var = None
    is_local = True
    is_demo = False

    def __init__(
        self,
        *,
        base_url: str,
        default_model: str,
        max_retries: int = 1,
        retry_backoff_seconds: float = 0.2,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = validate_provider_url(base_url, is_local=True)
        self._default_model = default_model
        self._max_retries = max_retries
        self._retry_backoff_seconds = retry_backoff_seconds
        self._transport = transport

    @property
    def base_url(self) -> str:
        return self._base_url

    @property
    def default_model(self) -> str:
        return self._default_model

    async def check_connection(self, timeout_seconds: float) -> ProviderHealth:
        started = time.perf_counter()
        try:
            models = await self.list_models(timeout_seconds)
            latency_ms = int(round((time.perf_counter() - started) * 1000))
            return ProviderHealth(
                provider_slug=self.slug,
                provider_type=self.provider_type,
                status="ok",
                is_local=True,
                is_demo=False,
                latency_ms=latency_ms,
                message=f"Connected to LM Studio ({len(models)} model(s) reported).",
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
                is_local=True,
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
            transport=self._transport,
        )
        return parse_models_payload(payload)

    async def generate(self, request: ModelRequest) -> ModelResponse:
        payload, latency_ms = await request_json_with_retries(
            method="POST",
            url=f"{self._base_url}/chat/completions",
            provider_type=self.provider_type,
            timeout_seconds=request.timeout_seconds,
            max_retries=self._max_retries,
            retry_backoff_seconds=self._retry_backoff_seconds,
            json_body=build_chat_body(request),
            transport=self._transport,
        )
        return parse_chat_completion_payload(
            payload,
            fallback_model=request.model,
            provider_type=self.provider_type,
            latency_ms=latency_ms,
        )
