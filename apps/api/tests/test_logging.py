"""Tests for structured JSON logging and redaction integration."""

import json
import logging

from agentforge_api.core.logging import JsonLogFormatter, configure_logging, correlation_id_var


def test_json_formatter_redacts_message_fields_and_exception() -> None:
    formatter = JsonLogFormatter()
    fake_secret = "sk-" + "Log" * 7
    token = correlation_id_var.set("req-123")
    try:
        try:
            raise RuntimeError(f"boom {fake_secret}")
        except RuntimeError:
            record = logging.LogRecord(
                name="agentforge_api.test",
                level=logging.ERROR,
                pathname=__file__,
                lineno=1,
                msg=f"request failed with {fake_secret}",
                args=(),
                exc_info=True,  # type: ignore[arg-type]
            )
            import sys

            record.exc_info = sys.exc_info()
            record.extra_fields = {"api_key": fake_secret, "max_tokens": 512}
            payload = json.loads(formatter.format(record))
    finally:
        correlation_id_var.reset(token)

    assert payload["correlation_id"] == "req-123"
    assert fake_secret not in payload["message"]
    assert fake_secret not in payload["exception"]
    assert payload["fields"]["api_key"] == "[REDACTED]"
    assert payload["fields"]["max_tokens"] == 512


def test_configure_logging_is_idempotent() -> None:
    logger = configure_logging("INFO")
    initial_count = len(logger.handlers)
    configure_logging("DEBUG")
    assert len(logger.handlers) == initial_count
    assert logger.level == logging.DEBUG
