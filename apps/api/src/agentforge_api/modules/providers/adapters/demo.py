"""Deterministic offline DemoAdapter requiring zero network calls or API keys."""

from agentforge_api.modules.providers.adapters.base import (
    ModelDescriptor,
    ModelRequest,
    ModelResponse,
    ProviderHealth,
    TokenUsage,
)

DEMO_DEFAULT_MODEL = "demo/deterministic-v1"


class DemoAdapter:
    """Offline adapter powering CI tests and first-run Demo Mode."""

    slug = "demo"
    display_name = "Demo Mode (Offline)"
    provider_type = "demo"
    default_model = DEMO_DEFAULT_MODEL
    base_url = None
    api_key_env_var = None
    is_local = True
    is_demo = True

    async def check_connection(self, _timeout_seconds: float) -> ProviderHealth:
        return ProviderHealth(
            provider_slug=self.slug,
            provider_type=self.provider_type,
            status="ok",
            is_local=True,
            is_demo=True,
            latency_ms=1,
            message="Offline DemoAdapter ready (no network or API key required).",
        )

    async def list_models(self, _timeout_seconds: float) -> list[ModelDescriptor]:
        return [
            ModelDescriptor(id=DEMO_DEFAULT_MODEL, owned_by="agentforge-demo"),
            ModelDescriptor(id="demo/security-review-v1", owned_by="agentforge-demo"),
        ]

    async def generate(self, request: ModelRequest) -> ModelResponse:
        prompt_words = len(request.prompt.split())
        prompt_tokens = max(1, prompt_words)
        preview = " ".join(request.prompt.split())[:120]
        reply = (
            f"[DEMO MODE — simulated output via {request.model}] "
            f"Received task ({prompt_words} words): {preview}. "
            "No external API was called and no files or database rows were changed."
        )
        completion_tokens = max(1, len(reply.split()))
        return ModelResponse(
            content=reply,
            model=request.model,
            provider_type=self.provider_type,
            is_demo=True,
            usage=TokenUsage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
            ),
            latency_ms=12,
            finish_reason="stop",
        )
