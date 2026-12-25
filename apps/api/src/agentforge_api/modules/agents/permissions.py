"""Least-privilege permission policy enforced for Agent Studio definitions."""

from collections.abc import Sequence

from agentforge_api.core.errors import AppError

ALLOWED_PERMISSION_SCOPES: frozenset[str] = frozenset(
    {
        "repo:read",
        "models:generate",
        "audit:read",
        "docs:write_draft",
    }
)

BLOCKED_PERMISSION_SCOPES: frozenset[str] = frozenset(
    {
        "shell:exec",
        "git:push",
        "git:merge",
        "fs:delete",
        "cloud:egress_override",
    }
)

DEFAULT_PERMISSION_SCOPES: tuple[str, ...] = ("repo:read", "models:generate")


def validate_permissions(scopes: Sequence[str]) -> list[str]:
    """Validate and deduplicate agent permission scopes under least-privilege policy."""
    normalized: list[str] = []
    seen: set[str] = set()

    for raw_scope in scopes:
        scope = raw_scope.strip().lower()
        if not scope:
            continue
        if scope in BLOCKED_PERMISSION_SCOPES:
            raise AppError(
                code="permission_denied_by_policy",
                status_code=400,
                message=(
                    f"Permission '{scope}' is locked by default in v0.1.0. "
                    "OS/container isolation and Approval Gates are required first."
                ),
            )
        if scope not in ALLOWED_PERMISSION_SCOPES:
            raise AppError(
                code="invalid_permission_scope",
                status_code=400,
                message=f"Unknown permission scope '{scope}'.",
            )
        if scope not in seen:
            seen.add(scope)
            normalized.append(scope)

    return normalized
