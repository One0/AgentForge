"""Outbound secret scanner guarding cloud LLM payloads (ADR-0007, T-08/T-09)."""

import re
from dataclasses import dataclass

from agentforge_api.core.errors import AppError

_SECRET_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "private_key_block",
        re.compile(r"-----BEGIN [A-Z0-9 ]{0,32}PRIVATE KEY-----"),
    ),
    (
        "anthropic_api_key",
        re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}"),
    ),
    (
        "openai_api_key",
        re.compile(r"\bsk-(?!ant-)(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}"),
    ),
    (
        "google_api_key",
        re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    ),
    (
        "github_token",
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{22,})"),
    ),
    (
        "aws_access_key",
        re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ),
    (
        "bearer_token",
        re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}"),
    ),
    (
        "env_secret_assignment",
        re.compile(
            r"(?i)\b(?:MYSQL_PASSWORD|OPENAI_API_KEY|ANTHROPIC_API_KEY|GEMINI_API_KEY|"
            r"GITHUB_TOKEN|API_KEY|SECRET_KEY)\s*=\s*['\"]?[^\s'\"]{8,}"
        ),
    ),
)


@dataclass(frozen=True)
class OutboundGuardResult:
    """Scan verdict containing rule identifiers only — never matched secret values."""

    blocked: bool
    matched_rules: tuple[str, ...]


def list_secret_guard_rules() -> tuple[str, ...]:
    """Return configured outbound secret guard rule identifiers."""
    return tuple(rule_name for rule_name, _ in _SECRET_RULES)


def scan_outbound_payload(*texts: str) -> OutboundGuardResult:
    """Inspect outbound strings for high-confidence credentials."""
    matched: list[str] = []
    for text in texts:
        if not text:
            continue
        for rule_name, pattern in _SECRET_RULES:
            if rule_name not in matched and pattern.search(text):
                matched.append(rule_name)
    return OutboundGuardResult(blocked=bool(matched), matched_rules=tuple(matched))


def enforce_outbound_secret_guard(*texts: str, enabled: bool = True) -> None:
    """Raise AppError(400) when enabled and high-confidence secrets appear in payload."""
    if not enabled:
        return
    result = scan_outbound_payload(*texts)
    if result.blocked:
        raise AppError(
            code="outbound_secret_detected",
            status_code=400,
            message=(
                "Outbound payload blocked because it appears to contain sensitive credentials. "
                "Remove secrets before sending content to a cloud provider."
            ),
            details={"matched_rules": list(result.matched_rules)},
        )
