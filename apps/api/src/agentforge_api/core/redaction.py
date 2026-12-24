"""Secret redaction utilities for logs, audit records, and error payloads."""

from collections.abc import Mapping
import re
from typing import Any

REDACTED_PLACEHOLDER = "[REDACTED]"
REDACTED_PRIVATE_KEY = "[REDACTED_PRIVATE_KEY]"
MAX_REDACTION_DEPTH = 8

_SAFE_TOKEN_METRICS = frozenset(
    {
        "token_count",
        "token_limit",
        "tokens_used",
        "tokens_per_second",
        "max_tokens",
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "input_tokens",
        "output_tokens",
    }
)

_SECRET_KEY_FRAGMENTS = (
    "password",
    "passwd",
    "secret",
    "api_key",
    "apikey",
    "authorization",
    "private_key",
    "credential",
    "cookie",
    "session_id",
    "token",
)

_PRIVATE_KEY_PATTERN = re.compile(
    r"(?s)-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----"
)
_URL_CREDENTIALS_PATTERN = re.compile(r"([a-zA-Z][a-zA-Z0-9+.\-]*://[^:/\s]+:)([^@/\s]+)(@)")
_BEARER_PATTERN = re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._\-+/=]{8,}")
_PROVIDER_KEY_PATTERNS = (
    re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_\-]{12,}\b"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{12,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{12,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{16,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b"),
)


def _is_secret_key(key: str) -> bool:
    normalized = key.strip().lower().replace("-", "_")
    if normalized in _SAFE_TOKEN_METRICS or normalized.endswith("_tokens"):
        return False
    return any(fragment in normalized for fragment in _SECRET_KEY_FRAGMENTS)


def redact_text(text: str) -> str:
    """Mask common credential and secret patterns inside free-form text."""
    sanitized = _PRIVATE_KEY_PATTERN.sub(REDACTED_PRIVATE_KEY, text)
    sanitized = _URL_CREDENTIALS_PATTERN.sub(rf"\1{REDACTED_PLACEHOLDER}\3", sanitized)
    sanitized = _BEARER_PATTERN.sub(rf"\1 {REDACTED_PLACEHOLDER}", sanitized)
    for pattern in _PROVIDER_KEY_PATTERNS:
        sanitized = pattern.sub(REDACTED_PLACEHOLDER, sanitized)
    return sanitized


def redact_value(
    value: Any,
    *,
    key: str | None = None,
    _depth: int = 0,
    max_depth: int = MAX_REDACTION_DEPTH,
) -> Any:
    """Recursively redact sensitive keys and secret-like strings."""
    if key is not None and _is_secret_key(key):
        return REDACTED_PLACEHOLDER
    if _depth >= max_depth:
        return "[REDACTED_MAX_DEPTH]"
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, Mapping):
        return {
            str(k): redact_value(v, key=str(k), _depth=_depth + 1, max_depth=max_depth)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [
            redact_value(item, _depth=_depth + 1, max_depth=max_depth)
            for item in value
        ]
    if isinstance(value, tuple):
        return tuple(
            redact_value(item, _depth=_depth + 1, max_depth=max_depth)
            for item in value
        )
    if isinstance(value, set):
        return {
            redact_value(item, _depth=_depth + 1, max_depth=max_depth)
            for item in value
        }
    return value


def redact_mapping(
    data: Mapping[str, Any],
    *,
    max_depth: int = MAX_REDACTION_DEPTH,
) -> dict[str, Any]:
    """Return a redacted shallow/nested dict copy of a mapping."""
    return {
        str(k): redact_value(v, key=str(k), _depth=0, max_depth=max_depth)
        for k, v in data.items()
    }
