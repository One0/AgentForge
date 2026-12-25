"""FastAPI routes for the AgentForge Model Gateway."""

from typing import Annotated

from fastapi import APIRouter, Depends

from agentforge_api.core.config import Settings, get_settings
from agentforge_api.modules.providers.schemas import (
    BudgetStatusResponse,
    GenerateRequest,
    GenerateResponse,
    ModelListResponse,
    ProviderListResponse,
    ProviderTestResponse,
)
from agentforge_api.modules.providers.service import ModelGatewayService

providers_router = APIRouter(prefix="/providers", tags=["providers"])
models_router = APIRouter(prefix="/models", tags=["models"])


def get_model_gateway(
    settings: Annotated[Settings, Depends(get_settings)],
) -> ModelGatewayService:
    """Construct a ModelGatewayService bound to current runtime settings."""
    return ModelGatewayService(settings)


@providers_router.get("", response_model=ProviderListResponse)
async def list_providers(
    gateway: Annotated[ModelGatewayService, Depends(get_model_gateway)],
) -> ProviderListResponse:
    """Return registered providers with locality, egress, and key-presence flags."""
    return gateway.list_providers()


@providers_router.post("/{slug}/test", response_model=ProviderTestResponse)
async def test_provider(
    slug: str,
    gateway: Annotated[ModelGatewayService, Depends(get_model_gateway)],
) -> ProviderTestResponse:
    """Run a non-destructive connectivity check against the selected provider."""
    return await gateway.test_provider(slug)


@providers_router.get("/{slug}/models", response_model=ModelListResponse)
async def list_provider_models(
    slug: str,
    gateway: Annotated[ModelGatewayService, Depends(get_model_gateway)],
) -> ModelListResponse:
    """Discover available models from the selected provider."""
    return await gateway.list_models(slug)


@models_router.post("/generate", response_model=GenerateResponse)
async def generate_completion(
    payload: GenerateRequest,
    gateway: Annotated[ModelGatewayService, Depends(get_model_gateway)],
) -> GenerateResponse:
    """Execute a bounded completion request through the Model Gateway policy gate."""
    return await gateway.generate(payload)


@models_router.get("/budget-status", response_model=BudgetStatusResponse)
def get_budget_status(
    gateway: Annotated[ModelGatewayService, Depends(get_model_gateway)],
) -> BudgetStatusResponse:
    """Return current UTC daily cloud token and estimated cost usage vs configured limits."""
    return gateway.get_budget_status()
