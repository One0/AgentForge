"""FastAPI routes for Agent Studio management and dry-run previews."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from agentforge_api.core.config import Settings, get_settings
from agentforge_api.modules.agents.schemas import (
    AgentCreateRequest,
    AgentDeleteResponse,
    AgentDryRunRequest,
    AgentDryRunResponse,
    AgentListResponse,
    AgentResponse,
    AgentRunListResponse,
    AgentUpdateRequest,
)
from agentforge_api.modules.agents.service import AgentService

agents_router = APIRouter(prefix="/agents", tags=["agents"])


def get_agent_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> AgentService:
    """Construct an AgentService bound to current runtime settings."""
    return AgentService(settings)


@agents_router.get("", response_model=AgentListResponse)
async def list_agents(
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> AgentListResponse:
    """List persisted agents along with allowed and locked permission scopes."""
    return service.list_agents()


@agents_router.post(
    "",
    response_model=AgentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_agent(
    payload: AgentCreateRequest,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> AgentResponse:
    """Create a least-privilege Agent Studio template."""
    return service.create_agent(payload)


@agents_router.get("/{slug}", response_model=AgentResponse)
async def get_agent(
    slug: str,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> AgentResponse:
    """Fetch a single agent configuration by slug."""
    return service.get_agent(slug)


@agents_router.patch("/{slug}", response_model=AgentResponse)
async def update_agent(
    slug: str,
    payload: AgentUpdateRequest,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> AgentResponse:
    """Update an agent configuration and increment its version counter."""
    return service.update_agent(slug, payload)


@agents_router.delete("/{slug}", response_model=AgentDeleteResponse)
async def delete_agent(
    slug: str,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> AgentDeleteResponse:
    """Delete an agent definition and cascade-delete its dry-run records."""
    return service.delete_agent(slug)


@agents_router.get("/{slug}/runs", response_model=AgentRunListResponse)
async def list_agent_runs(
    slug: str,
    service: Annotated[AgentService, Depends(get_agent_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> AgentRunListResponse:
    """List recent dry-run metadata entries for an agent."""
    return service.list_runs(slug, limit=limit)


@agents_router.post("/{slug}/dry-run", response_model=AgentDryRunResponse)
async def dry_run_agent(
    slug: str,
    payload: AgentDryRunRequest,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> AgentDryRunResponse:
    """Execute a bounded dry-run preview routed through ModelGatewayService."""
    return await service.dry_run(slug, payload)
