"""Typed application settings aligned with the root .env.example contract."""

import re
from functools import lru_cache
from typing import Literal, Self
from urllib.parse import urlparse

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "test", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
DeploymentProfile = Literal["local", "cloud"]
_PROVIDER_SLUG_PATTERN = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
CookieSameSite = Literal["lax", "strict"]
_COOKIE_NAME_PATTERN = re.compile(r"^[A-Za-z0-9._\-]{3,64}$")


def _is_secret_configured(secret: SecretStr) -> bool:
    return bool(secret.get_secret_value().strip())


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables and optional .env files."""

    model_config = SettingsConfigDict(
        env_file=("../../.env", ".env"),
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )

    agentforge_env: Environment = "development"
    agentforge_deployment_profile: DeploymentProfile = "local"
    agentforge_demo_mode: bool = True
    agentforge_allow_cloud_egress: bool = False
    agentforge_allow_github_egress: bool = False
    agentforge_outbound_secret_guard: bool = True
    agentforge_cloud_daily_token_limit: int = Field(default=200_000, ge=1, le=50_000_000)
    agentforge_cloud_daily_budget_usd: float = Field(default=2.0, gt=0.0, le=10_000.0)
    agentforge_cloud_fallback_chain: str = ""
    agentforge_auth_required_in_local: bool = False
    agentforge_auth_cookie_name: str = "agentforge_session"
    agentforge_auth_session_ttl_hours: int = Field(default=12, ge=1, le=720)
    agentforge_auth_cookie_secure: bool | None = None
    agentforge_auth_cookie_samesite: CookieSameSite = "lax"
    agentforge_auth_max_failed_attempts: int = Field(default=5, ge=3, le=50)
    agentforge_auth_lockout_minutes: int = Field(default=15, ge=1, le=1440)
    agentforge_auth_ip_window_minutes: int = Field(default=15, ge=1, le=120)
    agentforge_auth_ip_max_attempts: int = Field(default=20, ge=5, le=500)
    agentforge_bootstrap_admin_username: str = ""
    agentforge_bootstrap_admin_password: SecretStr = Field(default_factory=lambda: SecretStr(""))
    agentforge_log_level: LogLevel = "INFO"

    agentforge_api_host: str = "127.0.0.1"
    agentforge_api_port: int = Field(default=8000, ge=1, le=65535)
    agentforge_web_origin: str = "http://localhost:3000"

    mysql_host: str = "127.0.0.1"
    mysql_port: int = Field(default=3306, ge=1, le=65535)
    mysql_database: str = "agentforge"
    mysql_user: str = "agentforge_app"
    mysql_password: SecretStr = Field(default_factory=lambda: SecretStr(""))
    mysql_connect_timeout_seconds: int = Field(default=3, ge=1, le=30)

    lm_studio_base_url: str = "http://127.0.0.1:1234/v1"
    lm_studio_default_model: str = "nvidia/nemotron-3-nano-4b"

    openai_api_key: SecretStr = Field(default_factory=lambda: SecretStr(""))
    anthropic_api_key: SecretStr = Field(default_factory=lambda: SecretStr(""))
    gemini_api_key: SecretStr = Field(default_factory=lambda: SecretStr(""))
    agentforge_github_repo: str = "One0/AgentForge"
    agentforge_github_api_base_url: str = "https://api.github.com"
    agentforge_github_token: SecretStr = Field(default_factory=lambda: SecretStr(""))

    @field_validator("agentforge_env", mode="before")
    @classmethod
    def normalize_env(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("agentforge_deployment_profile", mode="before")
    @classmethod
    def normalize_deployment_profile(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("agentforge_log_level", mode="before")
    @classmethod
    def normalize_log_level(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @field_validator("agentforge_web_origin")
    @classmethod
    def validate_web_origin(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if "*" in cleaned:
            raise ValueError("Wildcard CORS origins are not allowed.")
        parsed = urlparse(cleaned)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("AGENTFORGE_WEB_ORIGIN must be a valid http(s) URL.")
        return cleaned

    @field_validator("lm_studio_base_url")
    @classmethod
    def validate_lm_studio_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        parsed = urlparse(cleaned)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("LM_STUDIO_BASE_URL must be a valid http(s) URL.")
        return cleaned

    @field_validator("agentforge_cloud_fallback_chain", mode="before")
    @classmethod
    def validate_cloud_fallback_chain(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        items = [part.strip().lower() for part in value.split(",") if part.strip()]
        for item in items:
            if not _PROVIDER_SLUG_PATTERN.fullmatch(item):
                raise ValueError(
                    f"Invalid provider slug in AGENTFORGE_CLOUD_FALLBACK_CHAIN: {item}"
                )
        return ",".join(dict.fromkeys(items))

    @property
    def cloud_fallback_providers(self) -> list[str]:
        return [p for p in self.agentforge_cloud_fallback_chain.split(",") if p]

    @field_validator("agentforge_auth_cookie_name")
    @classmethod
    def validate_cookie_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not _COOKIE_NAME_PATTERN.fullmatch(cleaned):
            raise ValueError("Invalid AGENTFORGE_AUTH_COOKIE_NAME format.")
        return cleaned

    @field_validator("agentforge_auth_cookie_samesite", mode="before")
    @classmethod
    def normalize_cookie_samesite(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @property
    def effective_cookie_secure(self) -> bool:
        if self.agentforge_auth_cookie_secure is not None:
            return self.agentforge_auth_cookie_secure
        return self.agentforge_deployment_profile == "cloud" and self.agentforge_env == "production"

    @model_validator(mode="after")
    def validate_cloud_production_origin(self) -> Self:
        if self.agentforge_deployment_profile == "cloud" and self.agentforge_env == "production":
            parsed = urlparse(self.agentforge_web_origin)
            if parsed.scheme != "https":
                raise ValueError(
                    "Cloud production profile requires an https:// AGENTFORGE_WEB_ORIGIN."
                )
            if self.agentforge_auth_cookie_secure is False:
                raise ValueError("Cloud production profile requires Secure session cookies.")
        return self

    @property
    def cors_origins(self) -> list[str]:
        origins = [self.agentforge_web_origin]
        if self.agentforge_env != "production":
            if self.agentforge_web_origin == "http://localhost:3000":
                origins.append("http://127.0.0.1:3000")
            elif self.agentforge_web_origin == "http://127.0.0.1:3000":
                origins.append("http://localhost:3000")
        return origins

    def safe_summary(self) -> dict[str, object]:
        """Return non-secret configuration flags safe for diagnostics and status endpoints."""
        return {
            "environment": self.agentforge_env,
            "deployment_profile": self.agentforge_deployment_profile,
            "auth_required": (
                self.agentforge_deployment_profile == "cloud"
                or self.agentforge_auth_required_in_local
            ),
            "demo_mode": self.agentforge_demo_mode,
            "cloud_egress_allowed": self.agentforge_allow_cloud_egress,
            "providers_configured": {
                "lm_studio": bool(self.lm_studio_base_url),
                "openai": _is_secret_configured(self.openai_api_key),
                "anthropic": _is_secret_configured(self.anthropic_api_key),
                "gemini": _is_secret_configured(self.gemini_api_key),
            },
            "database_password_configured": _is_secret_configured(self.mysql_password),
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings."""
    return Settings()
