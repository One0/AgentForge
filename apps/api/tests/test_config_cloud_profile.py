"""Unit tests for ADR-0007 deployment profile settings."""

import pytest
from pydantic import ValidationError

from agentforge_api.core.config import Settings


def test_default_deployment_profile_preserves_local_safety() -> None:
    cfg = Settings(_env_file=None)
    assert cfg.agentforge_deployment_profile == "local"
    assert cfg.agentforge_outbound_secret_guard is True
    assert cfg.agentforge_allow_cloud_egress is False


def test_cloud_production_profile_requires_https_web_origin() -> None:
    with pytest.raises(ValidationError, match="https://"):
        Settings(
            _env_file=None,
            agentforge_deployment_profile="CLOUD",
            agentforge_env="production",
            agentforge_web_origin="http://agentforge.example.com",
        )

    valid = Settings(
        _env_file=None,
        agentforge_deployment_profile=" cloud ",
        agentforge_env="production",
        agentforge_web_origin="https://agentforge.example.com/",
    )
    assert valid.agentforge_deployment_profile == "cloud"
    assert valid.agentforge_web_origin == "https://agentforge.example.com"


def test_cloud_development_profile_allows_loopback_http() -> None:
    cfg = Settings(
        _env_file=None,
        agentforge_deployment_profile="cloud",
        agentforge_env="development",
        agentforge_web_origin="http://127.0.0.1:3000",
    )
    assert cfg.agentforge_deployment_profile == "cloud"
    assert cfg.cors_origins == ["http://127.0.0.1:3000", "http://localhost:3000"]
