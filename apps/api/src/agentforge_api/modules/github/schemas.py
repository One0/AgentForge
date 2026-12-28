"""Pydantic contracts for the read-only GitHub Center API."""

from typing import Literal

from pydantic import BaseModel

GitHubMode = Literal["demo", "live"]


class GitHubPolicyPosture(BaseModel):
    read_only: bool
    required_scope: str
    blocked_scopes: list[str]
    github_egress_allowed: bool
    token_configured: bool
    api_base_url: str


class GitHubRepositorySummary(BaseModel):
    full_name: str
    default_branch: str
    visibility: str
    description: str | None
    license_spdx: str | None
    stars: int
    forks: int
    open_issues: int
    topics: list[str]
    html_url: str | None
    pushed_at: str | None


class GitHubPullRequestItem(BaseModel):
    number: int
    title: str
    state: str
    draft: bool
    author: str
    head_ref: str
    base_ref: str
    html_url: str | None
    updated_at: str | None


class GitHubReleaseItem(BaseModel):
    tag_name: str
    name: str
    prerelease: bool
    draft: bool
    published_at: str | None
    html_url: str | None


class GitHubWorkflowRunItem(BaseModel):
    id: int
    name: str
    head_branch: str
    head_sha: str
    event: str
    status: str
    conclusion: str | None
    html_url: str | None
    updated_at: str | None


class GitHubOverviewResponse(BaseModel):
    mode: GitHubMode
    source: str
    is_demo: bool
    repository: GitHubRepositorySummary
    pull_requests: list[GitHubPullRequestItem]
    releases: list[GitHubReleaseItem]
    workflow_runs: list[GitHubWorkflowRunItem]
    policy: GitHubPolicyPosture
    correlation_id: str
