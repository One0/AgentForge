"""FastAPI routes for Agent Teams management and orchestration runs."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from agentforge_api.core.config import Settings, get_settings
from agentforge_api.modules.teams.schemas import (
    TeamCreateRequest,
    TeamDeleteResponse,
    TeamListResponse,
    TeamResponse,
    TeamRunListResponse,
    TeamRunRequest,
    TeamRunResponse,
    TeamUpdateRequest,
)
from agentforge_api.modules.teams.service import TeamService

teams_router = APIRouter(prefix="/teams", tags=["teams"])


def get_team_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> TeamService:
    """Construct a TeamService bound to current runtime settings."""
    return TeamService(settings)


@teams_router.get("", response_model=TeamListResponse)
async def list_teams(
    service: Annotated[TeamService, Depends(get_team_service)],
) -> TeamListResponse:
    """List persisted agent teams with orchestration metadata."""
    return service.list_teams()


@teams_router.post(
    "",
    response_model=TeamResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_team(
    payload: TeamCreateRequest,
    service: Annotated[TeamService, Depends(get_team_service)],
) -> TeamResponse:
    """Create a multi-agent team definition."""
    return service.create_team(payload)


@teams_router.get("/{slug}", response_model=TeamResponse)
async def get_team(
    slug: str,
    service: Annotated[TeamService, Depends(get_team_service)],
) -> TeamResponse:
    """Fetch a single agent team definition by slug."""
    return service.get_team(slug)


@teams_router.patch("/{slug}", response_model=TeamResponse)
async def update_team(
    slug: str,
    payload: TeamUpdateRequest,
    service: Annotated[TeamService, Depends(get_team_service)],
) -> TeamResponse:
    """Update an agent team configuration and increment its version counter."""
    return service.update_team(slug, payload)


@teams_router.delete("/{slug}", response_model=TeamDeleteResponse)
async def delete_team(
    slug: str,
    service: Annotated[TeamService, Depends(get_team_service)],
) -> TeamDeleteResponse:
    """Delete an agent team and cascade-delete its memberships and run records."""
    return service.delete_team(slug)


@teams_router.get("/{slug}/runs", response_model=TeamRunListResponse)
async def list_team_runs(
    slug: str,
    service: Annotated[TeamService, Depends(get_team_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> TeamRunListResponse:
    """List recent redacted orchestration run metadata entries for a team."""
    return service.list_runs(slug, limit=limit)


@teams_router.post("/{slug}/run", response_model=TeamRunResponse)
async def run_team(
    slug: str,
    payload: TeamRunRequest,
    service: Annotated[TeamService, Depends(get_team_service)],
) -> TeamRunResponse:
    """Execute a bounded sequential or supervisor run via ModelGatewayService."""
    return await service.run_team(slug, payload)
