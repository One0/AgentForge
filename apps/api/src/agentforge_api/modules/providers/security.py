"""SSRF URL validation and allowlisted environment-variable key lookup."""

import ipaddress
import os
import re
from urllib.parse import urlsplit

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError

ALLOWED_API_KEY_ENV_VARS: frozenset[str] = frozenset(
    {
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "GEMINI_API_KEY",
    }
)

_NUMERIC_HOST_PATTERN = re.compile(r"^(?:0x[0-9a-f]+|\d+)$", re.IGNORECASE)
_HEX_OR_OCT_LABEL_PATTERN = re.compile(r"^(?:0x[0-9a-f]+|0[0-7]+|\d+)$", re.IGNORECASE)


def _is_ambiguous_ip_literal(hostname: str) -> bool:
    if _NUMERIC_HOST_PATTERN.fullmatch(hostname):
        return True
    labels = hostname.split(".")
    return len(labels) <= 4 and all(_HEX_OR_OCT_LABEL_PATTERN.fullmatch(lbl) for lbl in labels)


def validate_provider_url(
    raw_url: str,
    *,
    is_local: bool,
    allow_remote_local_override: bool = False,
    allowed_hosts: frozenset[str] | None = None,
) -> str:
    """Validate a provider base URL against SSRF and locality constraints."""
    cleaned = raw_url.strip().rstrip("/")
    parsed = urlsplit(cleaned)

    allowed_schemes = {"http", "https"} if is_local else {"https"}
    if parsed.scheme.lower() not in allowed_schemes:
        raise AppError(
            code="invalid_provider_url",
            status_code=400,
            message=f"Provider URL scheme must be one of: {', '.join(sorted(allowed_schemes))}.",
        )
    if parsed.username is not None or parsed.password is not None:
        raise AppError(
            code="invalid_provider_url",
            status_code=400,
            message="Embedded credentials in provider URLs are not allowed.",
        )
    if parsed.query or parsed.fragment:
        raise AppError(
            code="invalid_provider_url",
            status_code=400,
            message="Query parameters and fragments are not allowed in provider base URLs.",
        )

    hostname = (parsed.hostname or "").strip().lower()
    if not hostname:
        raise AppError(
            code="invalid_provider_url",
            status_code=400,
            message="Provider URL must include a valid host.",
        )

    if allowed_hosts is not None and hostname not in allowed_hosts:
        raise AppError(
            code="ssrf_blocked",
            status_code=400,
            message="Provider host is not on the configured allowlist.",
        )

    is_localhost_name = hostname == "localhost" or hostname.endswith(".localhost")
    ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address | None = None
    try:
        ip_obj = ipaddress.ip_address(hostname)
    except ValueError:
        ip_obj = None

    if ip_obj is None and not is_localhost_name and _is_ambiguous_ip_literal(hostname):
        raise AppError(
            code="ssrf_blocked",
            status_code=400,
            message="Ambiguous numeric IP literals are not allowed.",
        )

    if ip_obj is not None and (
        ip_obj.is_link_local or ip_obj.is_unspecified or ip_obj.is_multicast
    ):
        raise AppError(
            code="ssrf_blocked",
            status_code=400,
            message="Target IP address range is blocked by SSRF policy.",
        )

    if is_local:
        is_loopback = is_localhost_name or (ip_obj is not None and ip_obj.is_loopback)
        if not is_loopback and not allow_remote_local_override:
            raise AppError(
                code="ssrf_blocked",
                status_code=400,
                message="Local provider adapters may only target loopback addresses by default.",
            )
    else:
        if is_localhost_name:
            raise AppError(
                code="ssrf_blocked",
                status_code=400,
                message="Cloud provider adapters cannot target loopback hostnames.",
            )
        if ip_obj is not None and (ip_obj.is_loopback or ip_obj.is_private or ip_obj.is_reserved):
            raise AppError(
                code="ssrf_blocked",
                status_code=400,
                message="Cloud provider adapters cannot target private or loopback IPs.",
            )

    return cleaned


def validate_env_var_name(env_var_name: str) -> str:
    """Allow only explicitly approved provider API key environment variable names."""
    normalized = env_var_name.strip().upper()
    if normalized not in ALLOWED_API_KEY_ENV_VARS:
        raise AppError(
            code="invalid_env_var_reference",
            status_code=400,
            message="Referenced environment variable is not on the provider key allowlist.",
        )
    return normalized


def resolve_allowed_api_key(env_var_name: str, settings: Settings) -> str | None:
    """Read an allowlisted API key from Settings (with env fallback for tests)."""
    allowed = validate_env_var_name(env_var_name)
    mapping = {
        "OPENAI_API_KEY": settings.openai_api_key.get_secret_value(),
        "ANTHROPIC_API_KEY": settings.anthropic_api_key.get_secret_value(),
        "GEMINI_API_KEY": settings.gemini_api_key.get_secret_value(),
    }
    value = mapping.get(allowed, "").strip() or os.environ.get(allowed, "").strip()
    return value or None
