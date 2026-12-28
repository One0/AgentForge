"""FastAPI routes for the strictly read-only GitHub Center."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from agentforge_api.core.config import Settings, get_settings
from agentforge_api.modules.github.schemas import GitHubMode, GitHubOverviewResponse
from agentforge_api.modules.github.service import GitHubCenterService

github_router = APIRouter(prefix="/github", tags=["github"])


def get_github_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> GitHubCenterService:
    """Construct a GitHubCenterService bound to runtime settings."""
    return GitHubCenterService(settings)


@github_router.get("/overview", response_model=GitHubOverviewResponse)
async def get_github_overview(
    service: Annotated[GitHubCenterService, Depends(get_github_service)],
    mode: Annotated[GitHubMode | None, Query()] = None,
) -> GitHubOverviewResponse:
    """Return a read-only overview of repository metadata, PRs, releases, and CI runs."""
    return await service.get_overview(mode=mode)
