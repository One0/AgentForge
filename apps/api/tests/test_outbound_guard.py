"""Unit tests for outbound secret scanning (synthetic tokens built at runtime)."""

import pytest

from agentforge_api.core.errors import AppError
from agentforge_api.modules.providers.outbound_guard import (
    enforce_outbound_secret_guard,
    scan_outbound_payload,
)


def _synthetic_tokens() -> list[tuple[str, str]]:
    return [
        ("private_key_block", "-----BEGIN " + "OPENSSH PRIVATE KEY-----"),
        ("openai_api_key", "sk-" + "proj-" + ("a" * 24)),
        ("anthropic_api_key", "sk-" + "ant-" + ("b" * 24)),
        ("google_api_key", "AI" + "za" + ("C" * 35)),
        ("github_token", "gh" + "p_" + ("d" * 24)),
        ("aws_access_key", "AK" + "IA" + ("1" * 16)),
        ("bearer_token", "Bearer " + ("e" * 24)),
        ("env_secret_assignment", "MYSQL_" + "PASSWORD=" + ("f" * 12)),
    ]


@pytest.mark.parametrize(("expected_rule", "token"), _synthetic_tokens())
def test_scan_detects_high_confidence_secrets_without_echoing_values(
    expected_rule: str,
    token: str,
) -> None:
    result = scan_outbound_payload("", f"prompt snippet: {token}")
    assert result.blocked is True
    assert expected_rule in result.matched_rules

    with pytest.raises(AppError) as exc_info:
        enforce_outbound_secret_guard(token)
    assert exc_info.value.code == "outbound_secret_detected"
    assert exc_info.value.status_code == 400
    assert token not in exc_info.value.message
    assert token not in str(exc_info.value.details)


def test_scan_allows_benign_prompts_and_respects_disabled_flag() -> None:
    benign = "Summarize the modular monolith trade-offs in ADR-0001 and draft a checklist."
    assert scan_outbound_payload(benign).blocked is False
    enforce_outbound_secret_guard(benign)
    mention = "Configure OPENAI_API_KEY in .env without pasting its value."
    assert scan_outbound_payload(mention).blocked is False

    token = "sk-" + "proj-" + ("z" * 24)
    enforce_outbound_secret_guard(token, enabled=False)
