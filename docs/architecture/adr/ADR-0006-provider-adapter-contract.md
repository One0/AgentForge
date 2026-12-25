# ADR-0006: Model Gateway Provider Adapter Contract & Egress Policy

- **Status:** Accepted (design contract for Mission `009`)
- **Date:** 2026-12-24
- **Related ADRs:** [ADR-0001](ADR-0001-modular-monolith.md), [ADR-0005](ADR-0005-local-first-model-gateway.md) (superseded), [ADR-0007](ADR-0007-cloud-first-strategy-and-vps-hosting.md)

## Context

AgentForge must support local-first AI inference (Demo Mode and LM Studio running models such as Bionic Flint 24B) alongside optional cloud providers without coupling business logic to vendor SDKs, risking accidental code egress, or failing CI without paid API keys.

## Decision

Define a typed `ProviderAdapter` protocol inside `apps/api/src/agentforge_api/modules/providers/adapters/` and route every inference, health check, and model-discovery request through a single `ModelGatewayService`.

### 1. Required Adapter Interface (Target Contract)

- `provider_type: str` — canonical identifier (`demo`, `lm_studio`, `openai`, `anthropic`, `gemini`, `openai_compatible`).
- `is_local: bool` — explicit locality classification enforced by egress policy.
- `async check_connection(timeout_seconds: float) -> ProviderHealth` — non-destructive connectivity check (no billable generation).
- `async list_models(timeout_seconds: float) -> list[ModelDescriptor]` — returns discovered models with capabilities when reported.
- `async generate(request: ModelRequest) -> ModelResponse` — normalized response containing:
  - `content: str`, `model: str`, `provider_type: str`,
  - `is_demo: bool`,
  - `usage: TokenUsage` (`prompt_tokens`, `completion_tokens`, `total_tokens`),
  - `latency_ms: int`, `finish_reason: str`,
  - optional `tool_calls` (deferred/gated per module roadmap).
- Optional capability: `async stream(request: ModelRequest) -> AsyncIterator[ModelStreamChunk]` (for SSE in `v0.2.0` / later `v0.1` slice).

### 2. Planned `v0.1.0` Adapters

1. **`DemoAdapter` (`is_local=True`, `is_demo=True`):** Deterministic responses requiring zero network calls or API keys; powers the 30-second WOW experience and CI fixtures.
2. **`LMStudioAdapter` (`is_local=True`):** Uses `HTTPX` against the OpenAI-compatible `/v1/models` and `/v1/chat/completions` endpoints (default `http://127.0.0.1:1234/v1`). No vendor SDK required.
3. **One Opt-In Cloud Adapter (`is_local=False`):** Added behind the same interface (exact vendor selected at Mission `009` start). Disabled unless `AGENTFORGE_ALLOW_CLOUD_EGRESS=true` AND its `api_key_env_var` is present in runtime environment.

### 3. Mandatory Gateway Guardrails

- **Cloud Egress Gate:** Any call where `provider.is_local` is `False` while `settings.agentforge_allow_cloud_egress` is `False` MUST fail closed with `AppError(code="cloud_egress_denied", status_code=403)` and emit a redacted audit log event.
- **Explicit Key Lookup:** Resolve credentials via `SecretStr` from the environment variable referenced by `api_key_env_var` using an allowlisted set of env var names (never accept arbitrary env var names such as `PATH` or `MYSQL_PASSWORD` from API input).
- **SSRF Protection (required in Mission `009`):** Validate user-supplied `base_url` values carefully before issuing HTTP requests — restrict local adapters to loopback (`127.0.0.1`, `localhost`, `::1`) unless explicitly overridden by owner config, reject non-`http(s)` schemes, strip embedded credentials (`user:pass@host`), disallow redirects to unexpected hosts, and block link-local metadata endpoints (`169.254.169.254`).
- **Bounded Execution:** Enforce `timeout_seconds` (`1..300`), bounded `max_retries` (`0..10` with backoff on transient network/429/5xx only), and explicit `max_tokens`. Never retry non-idempotent requests blindly or swallow errors silently.
- **Error Normalization & Redaction:** Translate vendor HTTP failures into structured `AppError` payloads with upstream bodies sanitized through `redact_text()`.

## Alternatives Considered

- **Direct vendor SDK calls inside routers/agents:** Rejected — breaks portability, complicates mocking in CI, and scatters egress checks.
- **Heavy third-party gateway/proxy dependency (e.g., separate microservice):** Rejected for `v0.1.0` — conflicts with `ADR-0001` (Modular Monolith) and adds operational weight.

> **2026-12-25 Amendment (`ADR-0007`):** The `ProviderAdapter` contract now targets a **Cloud-First** provider trio (**OpenAI**, **Anthropic**, **Google Gemini**) while keeping `DemoAdapter` (offline CI/testing) and `LMStudioAdapter` (optional local fallback) behind the same interface. Runtime defaults remain gated by `AGENTFORGE_ALLOW_CLOUD_EGRESS` until outbound secret scrubbing and auth/TLS gates land.

## Consequences

- Adding a future provider (`Ollama`, `OpenRouter`, `Anthropic`, etc.) requires implementing one adapter class and registering it — without rewriting routers, agents, or UI contracts.
- CI stays free of paid API keys by running unit/contract tests against `DemoAdapter` and mocked `HTTPX` transports (`httpx.MockTransport`).
- Implementing SSRF validation and env-var allowlisting adds upfront work in `Mission 009`, directly mitigating high-severity credential and network risks.
