"""Shared protocol and typed DTOs for Model Gateway provider adapters."""

from dataclasses import dataclass
from typing import Literal, Protocol

ProviderHealthState = Literal["ok", "unreachable", "error"]


@dataclass(frozen=True, slots=True)
class TokenUsage:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


@dataclass(frozen=True, slots=True)
class ModelDescriptor:
    id: str
    owned_by: str | None = None


@dataclass(frozen=True, slots=True)
class ProviderHealth:
    provider_slug: str
    provider_type: str
    status: ProviderHealthState
    is_local: bool
    is_demo: bool
    latency_ms: int
    message: str


@dataclass(frozen=True, slots=True)
class ModelRequest:
    model: str
    prompt: str
    system_prompt: str | None
    max_tokens: int
    temperature: float
    timeout_seconds: float


@dataclass(frozen=True, slots=True)
class ModelResponse:
    content: str
    model: str
    provider_type: str
    is_demo: bool
    usage: TokenUsage
    latency_ms: int
    finish_reason: str


class ProviderAdapter(Protocol):
    """Contract implemented by every AgentForge model provider adapter."""

    @property
    def slug(self) -> str: ...

    @property
    def display_name(self) -> str: ...

    @property
    def provider_type(self) -> str: ...

    @property
    def default_model(self) -> str: ...

    @property
    def base_url(self) -> str | None: ...

    @property
    def api_key_env_var(self) -> str | None: ...

    @property
    def is_local(self) -> bool: ...

    @property
    def is_demo(self) -> bool: ...

    async def check_connection(self, timeout_seconds: float) -> ProviderHealth: ...

    async def list_models(self, timeout_seconds: float) -> list[ModelDescriptor]: ...

    async def generate(self, request: ModelRequest) -> ModelResponse: ...
