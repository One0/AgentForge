"""Deterministic offline GitHub snapshot for demo mode and CI."""

from agentforge_api.modules.github.schemas import (
    GitHubPullRequestItem,
    GitHubReleaseItem,
    GitHubRepositorySummary,
    GitHubWorkflowRunItem,
)


def build_demo_repository(repo_slug: str) -> GitHubRepositorySummary:
    """Return a clearly labeled offline snapshot approximating One0/AgentForge v0.3.0."""
    return GitHubRepositorySummary(
        full_name=repo_slug,
        default_branch="main",
        visibility="public",
        description=(
            "Cloud-First, Local-Capable AI agent orchestration, security command center, "
            "and SDLC workspace (offline demo snapshot)."
        ),
        license_spdx="Apache-2.0",
        stars=12,
        forks=2,
        open_issues=1,
        topics=[
            "ai-agents",
            "fastapi",
            "nextjs",
            "mysql",
            "security",
            "rbac",
            "docker",
        ],
        html_url=f"https://github.com/{repo_slug}",
        pushed_at="2026-12-28T11:58:00Z",
    )


def build_demo_pull_requests(repo_slug: str) -> list[GitHubPullRequestItem]:
    """Return recent merged milestone PR summaries for offline display."""
    base = f"https://github.com/{repo_slug}/pull"
    return [
        GitHubPullRequestItem(
            number=29,
            title="docs(missions): record Mission 027 pass and v0.3.0 release",
            state="merged",
            draft=False,
            author="One0",
            head_ref="docs/close-mission-027",
            base_ref="main",
            html_url=f"{base}/29",
            updated_at="2026-12-28T11:59:00Z",
        ),
        GitHubPullRequestItem(
            number=28,
            title="chore(release): prepare AgentForge v0.3.0",
            state="merged",
            draft=False,
            author="One0",
            head_ref="chore/release-v030",
            base_ref="main",
            html_url=f"{base}/28",
            updated_at="2026-12-26T14:29:00Z",
        ),
        GitHubPullRequestItem(
            number=27,
            title="feat(teams): add Agent Teams schemas, orchestration, RBAC, and /teams UI",
            state="merged",
            draft=False,
            author="One0",
            head_ref="feature/agent-teams",
            base_ref="main",
            html_url=f"{base}/27",
            updated_at="2026-12-26T14:04:00Z",
        ),
        GitHubPullRequestItem(
            number=26,
            title="chore(ops): pin multi-arch base images and record VPS pre-rollout gate pass",
            state="merged",
            draft=False,
            author="One0",
            head_ref="chore/vps-pre-rollout-gate",
            base_ref="main",
            html_url=f"{base}/26",
            updated_at="2026-12-26T13:37:00Z",
        ),
    ]


def build_demo_releases(repo_slug: str) -> list[GitHubReleaseItem]:
    """Return signed AgentForge release milestones for offline display."""
    base = f"https://github.com/{repo_slug}/releases/tag"
    return [
        GitHubReleaseItem(
            tag_name="v0.3.0",
            name="AgentForge v0.3.0 — Agent Teams, @sha256: Pinning & VPS Pre-Rollout Gate",
            prerelease=False,
            draft=False,
            published_at="2026-12-27T18:00:00Z",
            html_url=f"{base}/v0.3.0",
        ),
        GitHubReleaseItem(
            tag_name="v0.2.0",
            name="AgentForge v0.2.0 — Cloud-First, Auth/RBAC, Workflows & VPS Blueprint",
            prerelease=False,
            draft=False,
            published_at="2026-12-26T12:41:00Z",
            html_url=f"{base}/v0.2.0",
        ),
        GitHubReleaseItem(
            tag_name="v0.1.0",
            name="AgentForge v0.1.0 — Genesis",
            prerelease=False,
            draft=False,
            published_at="2026-12-25T16:00:00Z",
            html_url=f"{base}/v0.1.0",
        ),
    ]


def build_demo_workflow_runs(repo_slug: str) -> list[GitHubWorkflowRunItem]:
    """Return recent CI workflow run entries for offline display."""
    base = f"https://github.com/{repo_slug}/actions/runs"
    return [
        GitHubWorkflowRunItem(
            id=52299416781,
            name="CI",
            head_branch="main",
            head_sha="a9692a6",
            event="push",
            status="completed",
            conclusion="success",
            html_url=f"{base}/52299416781",
            updated_at="2026-12-28T12:01:00Z",
        ),
        GitHubWorkflowRunItem(
            id=52280459632,
            name="CI",
            head_branch="docs/close-mission-027",
            head_sha="83f9910",
            event="pull_request",
            status="completed",
            conclusion="success",
            html_url=f"{base}/52280459632",
            updated_at="2026-12-28T11:59:00Z",
        ),
        GitHubWorkflowRunItem(
            id=52128288503,
            name="CI",
            head_branch="main",
            head_sha="67bfd36",
            event="push",
            status="completed",
            conclusion="success",
            html_url=f"{base}/52128288503",
            updated_at="2026-12-26T14:32:00Z",
        ),
    ]
