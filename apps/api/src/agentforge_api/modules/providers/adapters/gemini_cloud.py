"""Opt-in Google Gemini cloud adapter gated by AGENTFORGE_ALLOW_CLOUD_EGRESS."""

import re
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

GEMINI_API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
GEMINI_ALLOWED_HOSTS: frozenset[str] = frozenset({"generativelanguage.googleapis.com"})
GEMINI_ENV_VAR = "GEMINI_API_KEY"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"

_GEMINI_MODEL_PATTERN = re.compile(r"^[A-Za-z0-9._\-]{1,128}$")


def _safe_non_negative_int(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(value, 0)


def validate_gemini_model_id(raw_model: str) -> str:
    """Strip an optional models/ prefix and prevent path injection in REST URLs."""
    cleaned = raw_model.strip()
    if cleaned.startswith("models/"):
        cleaned = cleaned.removeprefix("models/")
    if not _GEMINI_MODEL_PATTERN.fullmatch(cleaned):
        raise AppError(
            code="invalid_model_name",
            status_code=400,
            message="Gemini model identifier contains invalid characters.",
        )
    return cleaned


def build_gemini_generate_body(request: ModelRequest) -> dict[str, Any]:
    """Build a bounded Gemini generateContent request body."""
    body: dict[str, Any] = {
        "contents": [{"role": "user", "parts": [{"text": request.prompt}]}],
        "generationConfig": {
            "maxOutputTokens": request.max_tokens,
            "temperature": request.temperature,
        },
    }
    if request.system_prompt and request.system_prompt.strip():
        body["systemInstruction"] = {"parts": [{"text": request.system_prompt.strip()}]}
    return body


def parse_gemini_models_payload(payload: object) -> list[ModelDescriptor]:
    """Normalize Gemini /v1beta/models response into ModelDescriptor entries."""
    if not isinstance(payload, dict):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Gemini models response must be a JSON object.",
        )
    raw_models = payload.get("models")
    if not isinstance(raw_models, list):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Gemini models response did not contain a valid models list.",
        )
    descriptors: list[ModelDescriptor] = []
    for item in raw_models:
        if not isinstance(item, dict):
            continue
        methods = item.get("supportedGenerationMethods")
        if isinstance(methods, list) and "generateContent" not in methods:
            continue
        raw_name = item.get("name")
        if not isinstance(raw_name, str) or not raw_name.strip():
            continue
        model_id = raw_name.strip().removeprefix("models/")
        if model_id:
            descriptors.append(ModelDescriptor(id=model_id, owned_by="google"))
    return descriptors


def parse_gemini_generate_payload(
    payload: object,
    *,
    fallback_model: str,
    latency_ms: int,
) -> ModelResponse:
    """Normalize Gemini generateContent response into a ModelResponse."""
    if not isinstance(payload, dict):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Gemini response must be a JSON object.",
        )
    candidates = payload.get("candidates")
    if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
        raise AppError(
            code="provider_invalid_response",
            status_code=502,
            message="Gemini response did not include any candidate output.",
        )

    first = candidates[0]
    content_obj = first.get("content")
    text_parts: list[str] = []
    if isinstance(content_obj, dict):
        parts = content_obj.get("parts")
        if isinstance(parts, list):
            text_parts = [
                part["text"]
                for part in parts
                if isinstance(part, dict) and isinstance(part.get("text"), str)
            ]

    raw_usage = payload.get("usageMetadata")
    prompt_tokens = 0
    completion_tokens = 0
    total_tokens = 0
    if isinstance(raw_usage, dict):
        prompt_tokens = _safe_non_negative_int(raw_usage.get("promptTokenCount"))
        completion_tokens = _safe_non_negative_int(raw_usage.get("candidatesTokenCount"))
        reported_total = _safe_non_negative_int(raw_usage.get("totalTokenCount"))
        total_tokens = reported_total if reported_total > 0 else prompt_tokens + completion_tokens

    raw_model = payload.get("modelVersion")
    model_name = (
        raw_model.strip() if isinstance(raw_model, str) and raw_model.strip() else fallback_model
    )
    raw_finish = first.get("finishReason")
    finish_reason = (
        raw_finish.strip() if isinstance(raw_finish, str) and raw_finish.strip() else "STOP"
    )

    return ModelResponse(
        content="".join(text_parts),
        model=model_name,
        provider_type="gemini",
        is_demo=False,
        usage=TokenUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
        ),
        latency_ms=latency_ms,
        finish_reason=finish_reason,
    )


class GeminiCloudAdapter:
    """Opt-in cloud adapter targeting the allowlisted Google Gemini HTTPS endpoint."""

    slug = "gemini"
    display_name = "Google Gemini (Opt-in)"
    provider_type = "gemini"
    api_key_env_var = GEMINI_ENV_VAR
    is_local = False
    is_demo = False

    def __init__(
        self,
        *,
        api_key_loader: Callable[[], str | None],
        default_model: str = DEFAULT_GEMINI_MODEL,
        max_retries: int = 1,
        retry_backoff_seconds: float = 0.2,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        validate_env_var_name(self.api_key_env_var)
        self._base_url = validate_provider_url(
            GEMINI_API_BASE_URL,
            is_local=False,
            allowed_hosts=GEMINI_ALLOWED_HOSTS,
        )
        self._default_model = validate_gemini_model_id(default_model)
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
                message=f"Set {self.api_key_env_var} in the runtime environment to use Gemini.",
            )
        return {"x-goog-api-key": credential}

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
                message=f"Connected to Google Gemini ({len(models)} model(s) visible).",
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
        return parse_gemini_models_payload(payload)

    async def generate(self, request: ModelRequest) -> ModelResponse:
        model_id = validate_gemini_model_id(request.model)
        payload, latency_ms = await request_json_with_retries(
            method="POST",
            url=f"{self._base_url}/models/{model_id}:generateContent",
            provider_type=self.provider_type,
            timeout_seconds=request.timeout_seconds,
            max_retries=self._max_retries,
            retry_backoff_seconds=self._retry_backoff_seconds,
            headers=self._auth_headers(),
            json_body=build_gemini_generate_body(request),
            transport=self._transport,
        )
        return parse_gemini_generate_payload(
            payload,
            fallback_model=model_id,
            latency_ms=latency_ms,
        )
