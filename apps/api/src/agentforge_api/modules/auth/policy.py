"""Centralized fail-closed RBAC route policy and CSRF origin verification (T-02)."""

import re
from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlparse

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError

Role = Literal["viewer", "operator", "admin"]
AuthMode = Literal["session", "local_loopback"]

ROLE_RANK: dict[Role, int] = {
    "viewer": 1,
    "operator": 2,
    "admin": 3,
}

UNSAFE_HTTP_METHODS: frozenset[str] = frozenset({"POST", "PUT", "PATCH", "DELETE"})


@dataclass(frozen=True, slots=True)
class AuthPrincipal:
    user_id: str
    username: str
    role: Role
    auth_mode: AuthMode
    session_id: str | None


_VIEWER_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("GET", re.compile(r"^/api/v1/system/status$")),
    ("GET", re.compile(r"^/api/v1/providers$")),
    ("GET", re.compile(r"^/api/v1/providers/[^/]+/models$")),
    ("GET", re.compile(r"^/api/v1/models/budget-status$")),
    ("GET", re.compile(r"^/api/v1/agents$")),
    ("GET", re.compile(r"^/api/v1/agents/[^/]+$")),
    ("GET", re.compile(r"^/api/v1/agents/[^/]+/runs$")),
    ("GET", re.compile(r"^/api/v1/teams$")),
    ("GET", re.compile(r"^/api/v1/teams/[^/]+$")),
    ("GET", re.compile(r"^/api/v1/teams/[^/]+/runs$")),
    ("GET", re.compile(r"^/api/v1/github/overview$")),
    ("GET", re.compile(r"^/api/v1/security/overview$")),
    ("POST", re.compile(r"^/api/v1/security/scan-preview$")),
    ("GET", re.compile(r"^/api/v1/audit-logs$")),
    ("GET", re.compile(r"^/api/v1/workflows(?:/.*)?$")),
    ("GET", re.compile(r"^/api/v1/workflow-runs(?:/.*)?$")),
    ("GET", re.compile(r"^/api/v1/approvals(?:/.*)?$")),
)

_OPERATOR_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("POST", re.compile(r"^/api/v1/providers/[^/]+/test$")),
    ("POST", re.compile(r"^/api/v1/models/generate$")),
    ("POST", re.compile(r"^/api/v1/agents/[^/]+/dry-run$")),
    ("POST", re.compile(r"^/api/v1/teams/[^/]+/run$")),
    ("POST", re.compile(r"^/api/v1/workflows/[^/]+/runs$")),
    ("POST", re.compile(r"^/api/v1/workflow-runs/[^/]+/cancel$")),
)

_ADMIN_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("POST", re.compile(r"^/api/v1/agents$")),
    ("PATCH", re.compile(r"^/api/v1/agents/[^/]+$")),
    ("DELETE", re.compile(r"^/api/v1/agents/[^/]+$")),
    ("POST", re.compile(r"^/api/v1/teams$")),
    ("PATCH", re.compile(r"^/api/v1/teams/[^/]+$")),
    ("DELETE", re.compile(r"^/api/v1/teams/[^/]+$")),
    ("POST", re.compile(r"^/api/v1/approvals/[^/]+/decide$")),
    ("POST", re.compile(r"^/api/v1/workflows$")),
    ("PATCH", re.compile(r"^/api/v1/workflows/[^/]+$")),
    ("DELETE", re.compile(r"^/api/v1/workflows/[^/]+$")),
)


def is_auth_required(settings: Settings) -> bool:
    """Return True when valid cookie sessions must be enforced on API routes."""
    return (
        settings.agentforge_deployment_profile == "cloud"
        or settings.agentforge_auth_required_in_local
    )


def has_required_role(actual: Role, required: Role) -> bool:
    return ROLE_RANK[actual] >= ROLE_RANK[required]


def resolve_required_role(method: str, path: str) -> Role:
    """Resolve minimum role for an /api/v1/* endpoint; defaults fail-closed to admin."""
    upper_method = method.upper()
    normalized = path.rstrip("/") or "/"

    for rule_method, pattern in _ADMIN_RULES:
        if upper_method == rule_method and pattern.fullmatch(normalized):
            return "admin"

    for rule_method, pattern in _OPERATOR_RULES:
        if upper_method == rule_method and pattern.fullmatch(normalized):
            return "operator"

    for rule_method, pattern in _VIEWER_RULES:
        if upper_method == rule_method and pattern.fullmatch(normalized):
            return "viewer"

    return "admin"


def _extract_origin(raw_url: str) -> str | None:
    cleaned = raw_url.strip()
    if not cleaned or cleaned.lower() == "null":
        return None
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"


def verify_csrf_origin(
    *,
    method: str,
    origin_header: str | None,
    referer_header: str | None,
    allowed_origins: list[str],
) -> None:
    """Block cross-origin browser state mutations while allowing non-browser curl/TestClient."""
    if method.upper() not in UNSAFE_HTTP_METHODS:
        return

    allowed = {origin.rstrip("/").lower() for origin in allowed_origins}
    if origin_header is not None:
        normalized = _extract_origin(origin_header)
        if normalized is None or normalized not in allowed:
            raise AppError(
                code="csrf_origin_denied",
                status_code=403,
                message="Request origin is not allowed for state-changing cookie requests.",
            )
        return

    if referer_header is not None:
        normalized = _extract_origin(referer_header)
        if normalized is None or normalized not in allowed:
            raise AppError(
                code="csrf_origin_denied",
                status_code=403,
                message="Request referer is not allowed for state-changing cookie requests.",
            )
