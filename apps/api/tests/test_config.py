"""Tests for runtime configuration defaults and security validators."""

from pydantic import SecretStr, ValidationError
from pydantic_settings import SettingsConfigDict
import pytest

from agentforge_api.core.config import Settings


class _IsolatedSettings(Settings):
    model_config = SettingsConfigDict(
        env_file=None,
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )


def test_defaults_enforce_local_first_and_block_cloud_egress(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for key in (
        "AGENTFORGE_ENV",
        "AGENTFORGE_DEMO_MODE",
        "AGENTFORGE_ALLOW_CLOUD_EGRESS",
        "OPENAI_API_KEY",
        "MYSQL_PASSWORD",
    ):
        monkeypatch.delenv(key, raising=False)

    settings = _IsolatedSettings()

    assert settings.agentforge_env == "development"
    assert settings.agentforge_demo_mode is True
    assert settings.agentforge_allow_cloud_egress is False
    assert settings.cors_origins == ["http://localhost:3000"]


def test_normalizes_env_and_log_level() -> None:
    settings = _IsolatedSettings(
        agentforge_env="  PRODUCTION ",  # type: ignore[arg-type]
        agentforge_log_level=" debug ",  # type: ignore[arg-type]
    )
    assert settings.agentforge_env == "production"
    assert settings.agentforge_log_level == "DEBUG"


@pytest.mark.parametrize("bad_origin", ["*", "http://*", "ftp://localhost:3000", "localhost"])
def test_rejects_unsafe_cors_origins(bad_origin: str) -> None:
    with pytest.raises(ValidationError):
        _IsolatedSettings(agentforge_web_origin=bad_origin)


@pytest.mark.parametrize("bad_url", ["file:///etc/passwd", "not-a-url", "http://"])
def test_rejects_invalid_lm_studio_url(bad_url: str) -> None:
    with pytest.raises(ValidationError):
        _IsolatedSettings(lm_studio_base_url=bad_url)


def test_safe_summary_never_exposes_secret_values() -> None:
    fake_secret = "sk-" + "Test" * 6
    settings = _IsolatedSettings(
        openai_api_key=SecretStr(fake_secret),
        mysql_password=SecretStr("local-db-secret"),
    )

    summary = settings.safe_summary()
    rendered = str(summary)

    assert fake_secret not in rendered
    assert "local-db-secret" not in rendered
    assert summary["providers_configured"] == {
        "lm_studio": True,
        "openai": True,
        "anthropic": False,
        "gemini": False,
    }
    assert summary["database_password_configured"] is True
