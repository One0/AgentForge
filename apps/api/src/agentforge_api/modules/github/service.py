"""Strictly read-only GitHub Center service (offline demo + opt-in api.github.com)."""

from typing import Any

import httpx

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.core.logging import correlation_id_var
from agentforge_api.modules.github.demo_data import (
    build_demo_pull_requests,
    build_demo_releases,
    build_demo_repository,
    build_demo_workflow_runs,
)
from agentforge_api.modules.github.policy import (
    GITHUB_BLOCKED_SCOPES,
    GITHUB_READ_SCOPE,
    sanitize_github_html_url,
    validate_github_api_base_url,
    validate_github_repo,
)
from agentforge_api.modules.github.schemas import (
    GitHubMode,
    GitHubOverviewResponse,
    GitHubPolicyPosture,
    GitHubPullRequestItem,
    GitHubReleaseItem,
    GitHubRepositorySummary,
    GitHubWorkflowRunItem,
)

_DEFAULT_TIMEOUT_SECONDS = 8.0


def _as_int(value: object, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    return default


def _as_str(value: object, default: str = "") -> str:
    return value if isinstance(value, str) else default


def _as_opt_str(value: object) -> str | None:
    return value if isinstance(value, str) and value else None


def _parse_repository(raw: dict[str, Any], repo_slug: str) -> GitHubRepositorySummary:
    license_obj = raw.get("license")
    license_spdx: str | None = None
    if isinstance(license_obj, dict):
        spdx = license_obj.get("spdx_id")
        if isinstance(spdx, str) and spdx and spdx != "NOASSERTION":
            license_spdx = spdx

    raw_topics = raw.get("topics")
    topics = (
        [item for item in raw_topics if isinstance(item, str)][:20]
        if isinstance(raw_topics, list)
        else []
    )
    visibility = _as_str(raw.get("visibility"), "public")
    return GitHubRepositorySummary(
        full_name=_as_str(raw.get("full_name"), repo_slug),
        default_branch=_as_str(raw.get("default_branch"), "main"),
        visibility=visibility,
        description=_as_opt_str(raw.get("description")),
        license_spdx=license_spdx,
        stars=_as_int(raw.get("stargazers_count")),
        forks=_as_int(raw.get("forks_count")),
        open_issues=_as_int(raw.get("open_issues_count")),
        topics=topics,
        html_url=sanitize_github_html_url(raw.get("html_url")),
        pushed_at=_as_opt_str(raw.get("pushed_at")),
    )


def _parse_pull_requests(raw: object) -> list[GitHubPullRequestItem]:
    if not isinstance(raw, list):
        return []
    items: list[GitHubPullRequestItem] = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        user_obj = entry.get("user")
        author = (
            _as_str(user_obj.get("login"), "unknown") if isinstance(user_obj, dict) else "unknown"
        )
        head_obj = entry.get("head")
        head_ref = _as_str(head_obj.get("ref"), "") if isinstance(head_obj, dict) else ""
        base_obj = entry.get("base")
        base_ref = _as_str(base_obj.get("ref"), "main") if isinstance(base_obj, dict) else "main"
        merged_at = entry.get("merged_at")
        raw_state = _as_str(entry.get("state"), "open")
        state = "merged" if isinstance(merged_at, str) and merged_at else raw_state
        items.append(
            GitHubPullRequestItem(
                number=_as_int(entry.get("number")),
                title=_as_str(entry.get("title"), "Untitled PR"),
                state=state,
                draft=bool(entry.get("draft", False)),
                author=author,
                head_ref=head_ref,
                base_ref=base_ref,
                html_url=sanitize_github_html_url(entry.get("html_url")),
                updated_at=_as_opt_str(entry.get("updated_at")),
            )
        )
    return items


def _parse_releases(raw: object) -> list[GitHubReleaseItem]:
    if not isinstance(raw, list):
        return []
    items: list[GitHubReleaseItem] = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        tag_name = _as_str(entry.get("tag_name"), "")
        if not tag_name:
            continue
        items.append(
            GitHubReleaseItem(
                tag_name=tag_name,
                name=_as_str(entry.get("name"), tag_name),
                prerelease=bool(entry.get("prerelease", False)),
                draft=bool(entry.get("draft", False)),
                published_at=_as_opt_str(entry.get("published_at")),
                html_url=sanitize_github_html_url(entry.get("html_url")),
            )
        )
    return items


def _parse_workflow_runs(raw: object) -> list[GitHubWorkflowRunItem]:
    if not isinstance(raw, dict):
        return []
    runs = raw.get("workflow_runs")
    if not isinstance(runs, list):
        return []
    items: list[GitHubWorkflowRunItem] = []
    for entry in runs:
        if not isinstance(entry, dict):
            continue
        raw_sha = _as_str(entry.get("head_sha"), "")
        items.append(
            GitHubWorkflowRunItem(
                id=_as_int(entry.get("id")),
                name=_as_str(entry.get("name"), "CI"),
                head_branch=_as_str(entry.get("head_branch"), "main"),
                head_sha=raw_sha[:7] if raw_sha else "",
                event=_as_str(entry.get("event"), "push"),
                status=_as_str(entry.get("status"), "unknown"),
                conclusion=_as_opt_str(entry.get("conclusion")),
                html_url=sanitize_github_html_url(entry.get("html_url")),
                updated_at=_as_opt_str(entry.get("updated_at")),
            )
        )
    return items


class GitHubCenterService:
    """Provides read-only repository, PR, release, and CI visibility."""

    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._transport = transport

    def _build_policy(self, api_base_url: str) -> GitHubPolicyPosture:
        return GitHubPolicyPosture(
            read_only=True,
            required_scope=GITHUB_READ_SCOPE,
            blocked_scopes=list(GITHUB_BLOCKED_SCOPES),
            github_egress_allowed=self._settings.agentforge_allow_github_egress,
            token_configured=bool(
                self._settings.agentforge_github_token.get_secret_value().strip()
            ),
            api_base_url=api_base_url,
        )

    def _resolve_mode(self, requested: GitHubMode | None) -> GitHubMode:
        if requested is not None:
            return requested
        if self._settings.agentforge_demo_mode or not self._settings.agentforge_allow_github_egress:
            return "demo"
        return "live"

    async def _fetch_json(self, client: httpx.AsyncClient, path: str) -> Any:
        try:
            response = await client.get(path)
        except httpx.HTTPError as exc:
            raise AppError(
                code="github_upstream_error",
                status_code=502,
                message="Unable to reach the GitHub API endpoint.",
            ) from exc

        if response.status_code == 404:
            raise AppError(
                code="github_repo_not_found",
                status_code=404,
                message="Configured GitHub repository or resource was not found.",
            )
        if response.status_code == 429:
            raise AppError(
                code="github_rate_limited",
                status_code=429,
                message="GitHub API rate limit reached; retry later or switch to Demo mode.",
            )
        if response.status_code >= 400:
            raise AppError(
                code="github_upstream_error",
                status_code=502,
                message=f"GitHub API returned unexpected HTTP {response.status_code}.",
            )
        try:
            return response.json()
        except ValueError as exc:
            raise AppError(
                code="github_upstream_error",
                status_code=502,
                message="GitHub API returned invalid JSON.",
            ) from exc

    async def get_overview(self, *, mode: GitHubMode | None = None) -> GitHubOverviewResponse:
        repo_slug = validate_github_repo(self._settings.agentforge_github_repo)
        api_base_url = validate_github_api_base_url(self._settings.agentforge_github_api_base_url)
        resolved_mode = self._resolve_mode(mode)
        policy = self._build_policy(api_base_url)
        corr_id = correlation_id_var.get()

        if resolved_mode == "demo":
            return GitHubOverviewResponse(
                mode="demo",
                source="demo_snapshot",
                is_demo=True,
                repository=build_demo_repository(repo_slug),
                pull_requests=build_demo_pull_requests(repo_slug),
                releases=build_demo_releases(repo_slug),
                workflow_runs=build_demo_workflow_runs(repo_slug),
                policy=policy,
                correlation_id=corr_id,
            )

        if not self._settings.agentforge_allow_github_egress:
            raise AppError(
                code="github_egress_denied",
                status_code=403,
                message=(
                    "Live GitHub API reads are blocked while AGENTFORGE_ALLOW_GITHUB_EGRESS=false. "
                    "Use demo mode or enable GitHub egress explicitly."
                ),
            )

        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "AgentForge-GitHubCenter/0.4-dev",
        }
        token = self._settings.agentforge_github_token.get_secret_value().strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"

        async with httpx.AsyncClient(
            base_url=api_base_url,
            headers=headers,
            timeout=_DEFAULT_TIMEOUT_SECONDS,
            follow_redirects=False,
            transport=self._transport,
        ) as client:
            raw_repo = await self._fetch_json(client, f"/repos/{repo_slug}")
            if not isinstance(raw_repo, dict):
                raise AppError(
                    code="github_upstream_error",
                    status_code=502,
                    message="GitHub repository payload had an unexpected format.",
                )
            raw_pulls = await self._fetch_json(
                client,
                f"/repos/{repo_slug}/pulls?state=all&per_page=8",
            )
            raw_releases = await self._fetch_json(
                client,
                f"/repos/{repo_slug}/releases?per_page=5",
            )
            raw_runs = await self._fetch_json(
                client,
                f"/repos/{repo_slug}/actions/runs?per_page=8",
            )

        return GitHubOverviewResponse(
            mode="live",
            source="github_api",
            is_demo=False,
            repository=_parse_repository(raw_repo, repo_slug),
            pull_requests=_parse_pull_requests(raw_pulls),
            releases=_parse_releases(raw_releases),
            workflow_runs=_parse_workflow_runs(raw_runs),
            policy=policy,
            correlation_id=corr_id,
        )
