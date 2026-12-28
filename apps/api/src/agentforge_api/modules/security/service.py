"""Security Center posture evaluation, telemetry aggregation, and in-memory secret preview."""

import logging
from datetime import UTC, datetime

from sqlalchemy.exc import SQLAlchemyError

from agentforge_api.core.config import Settings
from agentforge_api.core.logging import correlation_id_var
from agentforge_api.modules.agents.permissions import (
    ALLOWED_PERMISSION_SCOPES,
    BLOCKED_PERMISSION_SCOPES,
)
from agentforge_api.modules.auth.policy import is_auth_required
from agentforge_api.modules.providers.outbound_guard import (
    list_secret_guard_rules,
    scan_outbound_payload,
)
from agentforge_api.modules.providers.security import ALLOWED_API_KEY_ENV_VARS
from agentforge_api.modules.security.repository import (
    SecurityTelemetryRepository,
    SqlAlchemySecurityTelemetryRepository,
)
from agentforge_api.modules.security.schemas import (
    SecretScanPreviewResponse,
    SecurityConfigFlags,
    SecurityOverviewResponse,
    SecurityPolicyMatrix,
    SecurityPostureCheck,
    SecurityPostureSummary,
    SecurityTelemetry,
)
from agentforge_api.modules.workflows.policy import (
    ALLOWED_ACTION_TYPES,
    BLOCKED_ACTION_TYPES,
)

logger = logging.getLogger("agentforge_api.security.service")


def _is_secret_set(raw: str) -> bool:
    return bool(raw.strip())


def _build_checks(settings: Settings, config: SecurityConfigFlags) -> list[SecurityPostureCheck]:
    guard_check = SecurityPostureCheck(
        id="outbound_secret_guard",
        label="Outbound Secret Guard",
        status="pass" if config.outbound_secret_guard else "fail",
        value="ENABLED" if config.outbound_secret_guard else "DISABLED",
        detail=(
            "High-confidence credentials are blocked before leaving to cloud providers."
            if config.outbound_secret_guard
            else (
                "Outbound credential scanning is disabled; enable AGENTFORGE_OUTBOUND_SECRET_GUARD."
            )
        ),
    )
    egress_check = SecurityPostureCheck(
        id="cloud_egress_policy",
        label="Cloud LLM Egress Gate",
        status="pass" if not config.cloud_egress_allowed else "warn",
        value="OFF" if not config.cloud_egress_allowed else "ENABLED",
        detail=(
            "Cloud LLM egress is blocked by default (independent of GitHub Live reads)."
            if not config.cloud_egress_allowed
            else ("AGENTFORGE_ALLOW_CLOUD_EGRESS=true enables configured cloud LLM adapters.")
        ),
    )
    auth_check = SecurityPostureCheck(
        id="auth_enforcement",
        label="Session & RBAC Enforcement",
        status="pass" if config.auth_required else "warn",
        value="REQUIRED" if config.auth_required else "LOCAL BYPASS",
        detail=(
            (
                "Cookie sessions and fail-closed RBAC (viewer/operator/admin) "
                "are enforced on API calls."
            )
            if config.auth_required
            else (
                "Local loopback development allows unauthenticated access "
                "(set AGENTFORGE_AUTH_REQUIRED_IN_LOCAL=true or cloud profile to enforce)."
            )
        ),
    )
    cookie_secure_check = SecurityPostureCheck(
        id="cookie_secure_flag",
        label="Session Cookie Secure Flag",
        status="pass" if config.cookie_secure else "warn",
        value="SECURE" if config.cookie_secure else "HTTP (LOCAL)",
        detail=(
            "Session cookies are restricted to HTTPS transport."
            if config.cookie_secure
            else "Non-Secure cookie is expected only on local http://127.0.0.1 development."
        ),
    )
    cookie_samesite_check = SecurityPostureCheck(
        id="cookie_samesite_policy",
        label="Cookie SameSite & CSRF Guard",
        status="pass",
        value=config.cookie_samesite.upper(),
        detail="Origin/Referer verification protects state-changing cookie requests.",
    )
    db_password_set = _is_secret_set(settings.mysql_password.get_secret_value())
    db_check = SecurityPostureCheck(
        id="database_password",
        label="Database Password Configured",
        status="pass" if db_password_set else "warn",
        value="CONFIGURED" if db_password_set else "UNSET",
        detail=(
            "MYSQL_PASSWORD is populated (value is never exposed via diagnostics)."
            if db_password_set
            else "MYSQL_PASSWORD is empty; expected only during offline unit test runs."
        ),
    )
    github_ro_check = SecurityPostureCheck(
        id="github_read_only",
        label="GitHub Center Surface",
        status="pass",
        value="READ-ONLY",
        detail="Only GET /api/v1/github/overview is exposed; git:push and git:merge remain locked.",
    )
    demo_check = SecurityPostureCheck(
        id="demo_mode_default",
        label="Offline Demo Adapter",
        status="pass" if config.demo_mode else "info",
        value="ACTIVE" if config.demo_mode else "OFF",
        detail=(
            "Deterministic DemoAdapter is enabled for zero-egress testing and previews."
            if config.demo_mode
            else "Demo mode is disabled; live providers handle generation when egress is allowed."
        ),
    )
    github_egress_check = SecurityPostureCheck(
        id="github_egress_policy",
        label="GitHub Live Egress",
        status="pass" if not config.github_egress_allowed else "info",
        value="OFF" if not config.github_egress_allowed else "READ-ONLY",
        detail=(
            "GitHub live API reads are disabled; offline demo mode remains available."
            if not config.github_egress_allowed
            else (
                "AGENTFORGE_ALLOW_GITHUB_EGRESS=true permits read-only api.github.com "
                "requests only and does not enable cloud LLM adapters."
            )
        ),
    )
    return [
        guard_check,
        egress_check,
        github_egress_check,
        auth_check,
        cookie_secure_check,
        cookie_samesite_check,
        db_check,
        github_ro_check,
        demo_check,
    ]


class SecurityCenterService:
    """Builds read-only posture summaries and executes in-memory secret scans."""

    def __init__(
        self,
        settings: Settings,
        telemetry_repo: SecurityTelemetryRepository | None = None,
    ) -> None:
        self._settings = settings
        self._telemetry_repo = telemetry_repo or SqlAlchemySecurityTelemetryRepository()

    def get_overview(self) -> SecurityOverviewResponse:
        s = self._settings
        config = SecurityConfigFlags(
            environment=s.agentforge_env,
            deployment_profile=s.agentforge_deployment_profile,
            demo_mode=s.agentforge_demo_mode,
            auth_required=is_auth_required(s),
            cookie_secure=s.effective_cookie_secure,
            cookie_samesite=s.agentforge_auth_cookie_samesite,
            cloud_egress_allowed=s.agentforge_allow_cloud_egress,
            github_egress_allowed=s.agentforge_allow_github_egress,
            outbound_secret_guard=s.agentforge_outbound_secret_guard,
            daily_cloud_token_limit=s.agentforge_cloud_daily_token_limit,
            daily_cloud_budget_usd=s.agentforge_cloud_daily_budget_usd,
            cloud_fallback_providers=s.cloud_fallback_providers,
            github_repo=s.agentforge_github_repo,
            github_token_configured=_is_secret_set(s.agentforge_github_token.get_secret_value()),
            providers_configured={
                "lm_studio": bool(s.lm_studio_base_url),
                "openai": _is_secret_set(s.openai_api_key.get_secret_value()),
                "anthropic": _is_secret_set(s.anthropic_api_key.get_secret_value()),
                "gemini": _is_secret_set(s.gemini_api_key.get_secret_value()),
            },
        )
        checks = _build_checks(s, config)
        summary = SecurityPostureSummary(
            pass_count=sum(1 for c in checks if c.status == "pass"),
            warn_count=sum(1 for c in checks if c.status == "warn"),
            fail_count=sum(1 for c in checks if c.status == "fail"),
            info_count=sum(1 for c in checks if c.status == "info"),
        )
        policies = SecurityPolicyMatrix(
            agent_allowed_scopes=sorted(ALLOWED_PERMISSION_SCOPES),
            agent_blocked_scopes=sorted(BLOCKED_PERMISSION_SCOPES),
            workflow_allowed_actions=sorted(ALLOWED_ACTION_TYPES),
            workflow_blocked_actions=sorted(BLOCKED_ACTION_TYPES),
            allowed_api_key_env_vars=sorted(ALLOWED_API_KEY_ENV_VARS),
            secret_guard_rules=list(list_secret_guard_rules()),
        )

        try:
            counts, recent_alerts = self._telemetry_repo.collect(now=datetime.now(UTC))
            telemetry = SecurityTelemetry(
                available=True,
                source="mysql_aggregate",
                counts=counts,
                recent_alerts=recent_alerts,
            )
        except SQLAlchemyError:
            logger.warning("Security telemetry unavailable; returning posture without DB counts")
            telemetry = SecurityTelemetry(
                available=False,
                source="unavailable",
                counts=None,
                recent_alerts=[],
                note="Database telemetry is unreachable right now; posture checks remain active.",
            )

        return SecurityOverviewResponse(
            summary=summary,
            checks=checks,
            config=config,
            policies=policies,
            telemetry=telemetry,
            correlation_id=correlation_id_var.get(),
        )

    def scan_preview(self, text: str) -> SecretScanPreviewResponse:
        """Run outbound_guard rules in memory; never persist or log submitted text."""
        result = scan_outbound_payload(text)
        return SecretScanPreviewResponse(
            guard_enabled=self._settings.agentforge_outbound_secret_guard,
            blocked=result.blocked,
            matched_rules=list(result.matched_rules),
            rules_checked=len(list_secret_guard_rules()),
            input_length=len(text),
            persisted=False,
            correlation_id=correlation_id_var.get(),
        )
