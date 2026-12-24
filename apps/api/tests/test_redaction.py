"""Tests for secret redaction helpers."""

from agentforge_api.core.redaction import (
    REDACTED_PLACEHOLDER,
    REDACTED_PRIVATE_KEY,
    redact_mapping,
    redact_text,
    redact_value,
)


def test_redact_mapping_masks_secrets_and_preserves_token_metrics() -> None:
    payload = {
        "Authorization": "Bearer " + "abcd1234" * 3,
        "openai-api-key": "sk-" + "x9" * 10,
        "mysql_password": "local-secret-value",
        "max_tokens": 4096,
        "prompt_tokens": 120,
        "completion_tokens": 45,
        "nested": {"session_id": "sess-12345", "status": "ok"},
        "items": [{"token": "should-hide"}, "safe"],
        "pair": ("sk-" + "q7" * 10, 42),
        "flags": {"ok"},
    }

    sanitized = redact_mapping(payload)

    assert sanitized["Authorization"] == REDACTED_PLACEHOLDER
    assert sanitized["openai-api-key"] == REDACTED_PLACEHOLDER
    assert sanitized["mysql_password"] == REDACTED_PLACEHOLDER
    assert sanitized["max_tokens"] == 4096
    assert sanitized["prompt_tokens"] == 120
    assert sanitized["completion_tokens"] == 45
    assert sanitized["nested"] == {"session_id": REDACTED_PLACEHOLDER, "status": "ok"}
    assert sanitized["items"] == [{"token": REDACTED_PLACEHOLDER}, "safe"]
    assert sanitized["pair"] == (REDACTED_PLACEHOLDER, 42)
    assert sanitized["flags"] == {"ok"}


def test_redact_text_masks_common_secret_patterns() -> None:
    fake_openai = "sk-" + "Ab12" * 5
    fake_github = "gho_" + "Z9" * 10
    fake_gemini = "AIza" + "0a" * 12
    fake_db_url = "mysql+pymysql://agentforge:superSecret@127.0.0.1:3306/agentforge"
    fake_key = "-----BEGIN " + "PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----"

    text = f"o={fake_openai} g={fake_github} m={fake_gemini} db={fake_db_url} k={fake_key}"
    result = redact_text(text)

    assert fake_openai not in result
    assert fake_github not in result
    assert fake_gemini not in result
    assert "superSecret" not in result
    assert REDACTED_PRIVATE_KEY in result


def test_redact_value_guards_against_excessive_recursion() -> None:
    nested: dict[str, object] = {"leaf": "ok"}
    for _ in range(12):
        nested = {"child": nested}

    result = redact_value(nested, max_depth=4)
    assert "[REDACTED_MAX_DEPTH]" in str(result)
