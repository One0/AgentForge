"""Security validation rules for the read-only GitHub Center module."""

import re
from urllib.parse import urlsplit

from agentforge_api.core.errors import AppError
from agentforge_api.modules.agents.permissions import (
    ALLOWED_PERMISSION_SCOPES,
    BLOCKED_PERMISSION_SCOPES,
)
from agentforge_api.modules.providers.security import validate_provider_url

GITHUB_API_ALLOWED_HOSTS: frozenset[str] = frozenset({"api.github.com"})
_REPO_SEGMENT_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
GITHUB_READ_SCOPE = "repo:read"
GITHUB_BLOCKED_SCOPES: tuple[str, ...] = tuple(sorted(BLOCKED_PERMISSION_SCOPES))
GITHUB_ALLOWED_SCOPES: tuple[str, ...] = tuple(sorted(ALLOWED_PERMISSION_SCOPES))


def validate_github_repo(raw_repo: str) -> str:
    """Validate an owner/repo slug and reject path traversal or extra segments."""
    cleaned = raw_repo.strip()
    parts = cleaned.split("/")
    if len(parts) != 2:
        raise AppError(
            code="invalid_github_repo",
            status_code=400,
            message="GitHub repository must follow the 'owner/repo' format.",
        )
    owner, repo = parts
    if (
        not _REPO_SEGMENT_PATTERN.fullmatch(owner)
        or not _REPO_SEGMENT_PATTERN.fullmatch(repo)
        or owner in {".", ".."}
        or repo in {".", ".."}
    ):
        raise AppError(
            code="invalid_github_repo",
            status_code=400,
            message="GitHub repository owner or name contains invalid characters.",
        )
    return f"{owner}/{repo}"


def validate_github_api_base_url(raw_url: str) -> str:
    """Enforce HTTPS, allowlisted api.github.com host, and root-only API base URL."""
    cleaned = validate_provider_url(
        raw_url,
        is_local=False,
        allowed_hosts=GITHUB_API_ALLOWED_HOSTS,
    )
    parsed = urlsplit(cleaned)
    if parsed.path not in {"", "/"}:
        raise AppError(
            code="ssrf_blocked",
            status_code=400,
            message="GitHub API base URL cannot include a custom path prefix.",
        )
    return cleaned


def sanitize_github_html_url(raw_url: object) -> str | None:
    """Keep only HTTPS links targeting github.com without embedded credentials."""
    if not isinstance(raw_url, str):
        return None
    cleaned = raw_url.strip()
    if not cleaned:
        return None
    parsed = urlsplit(cleaned)
    if parsed.scheme.lower() != "https" or (parsed.hostname or "").lower() != "github.com":
        return None
    if parsed.username is not None or parsed.password is not None:
        return None
    return cleaned
