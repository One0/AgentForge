"""Opt-in OpenAI cloud adapter strictly gated by AGENTFORGE_ALLOW_CLOUD_EGRESS."""

import time
from collections.abc import Callable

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
from agentforge_api.modules.providers.security import (
    validate_env_var_name,
    validate_provider_url,
)

OPENAI_API_BASE_URL = "https://api.openai.com/v1"
OPENAI_ALLOWED_HOSTS: frozenset[str] = frozenset({"api.openai.com"})
OPENAI_ENV_VAR = "OPENAI_API_KEY"


class OpenAICloudAdapter:
    """Opt-in cloud adapter targeting the allowlisted OpenAI HTTPS endpoint."""

    slug = "openai"
    display_name = "OpenAI Cloud (Opt-in)"
    provider_type = "openai"
    default_model = "gpt-4.1-mini"
    api_key_env_var = OPENAI_ENV_VAR
    is_local = False
    is_demo = False

    def __init__(
        self,
        *,
        api_key_loader: Callable[[], str | None],
        max_retries: int = 1,
        retry_backoff_seconds: float = 0.2,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        validate_env_var_name(self.api_key_env_var)
        self._base_url = validate_provider_url(
            OPENAI_API_BASE_URL,
            is_local=False,
            allowed_hosts=OPENAI_ALLOWED_HOSTS,
        )
        self._api_key_loader = api_key_loader
        self._max_retries = max_retries
        self._retry_backoff_seconds = retry_backoff_seconds
        self._transport = transport

    @property
    def base_url(self) -> str:
        return self._base_url

    def _auth_headers(self) -> dict[str, str]:
        credential = self._api_key_loader()
        if not credential:
            raise AppError(
                code="provider_key_missing",
                status_code=400,
                message=f"Set {self.api_key_env_var} in the runtime environment to use OpenAI.",
            )
        return {"Authorization": f"Bearer {credential}"}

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
                message=f"Connected to OpenAI ({len(models)} model(s) visible).",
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
        return parse_models_payload(payload)

    async def generate(self, request: ModelRequest) -> ModelResponse:
        payload, latency_ms = await request_json_with_retries(
            method="POST",
            url=f"{self._base_url}/chat/completions",
            provider_type=self.provider_type,
            timeout_seconds=request.timeout_seconds,
            max_retries=self._max_retries,
            retry_backoff_seconds=self._retry_backoff_seconds,
            headers=self._auth_headers(),
            json_body=build_chat_body(request),
            transport=self._transport,
        )
        return parse_chat_completion_payload(
            payload,
            fallback_model=request.model,
            provider_type=self.provider_type,
            latency_ms=latency_ms,
        )
