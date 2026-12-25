"""Authentication, session lifecycle, rate limiting, and admin user management service."""

import logging
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.core.logging import correlation_id_var
from agentforge_api.modules.audit.models import AuditLogRecord, build_audit_log
from agentforge_api.modules.auth.models import AuthSessionRecord, UserRecord
from agentforge_api.modules.auth.policy import (
    AuthPrincipal,
    Role,
    is_auth_required,
)
from agentforge_api.modules.auth.repository import (
    AuthRepository,
    SqlAlchemyAuthRepository,
    ensure_utc,
)
from agentforge_api.modules.auth.schemas import (
    AuthMeResponse,
    AuthUserResponse,
    LoginRequest,
    UserCreateRequest,
    UserListResponse,
    UserUpdateRequest,
)
from agentforge_api.modules.auth.security import (
    consume_dummy_verification,
    generate_session_credential,
    hash_password,
    hash_session_credential,
    normalize_username,
    validate_password_strength,
    verify_password,
)
from agentforge_api.modules.providers.service import persist_audit_log

logger = logging.getLogger("agentforge_api.auth")

AuditWriter = Callable[[AuditLogRecord], bool]


def _to_user_response(record: UserRecord) -> AuthUserResponse:
    return AuthUserResponse(
        id=record.id,
        username=record.username,
        display_name=record.display_name,
        role=cast(Role, record.role),
        is_active=record.is_active,
        last_login_at=ensure_utc(record.last_login_at) if record.last_login_at else None,
        created_at=ensure_utc(record.created_at) if record.created_at else None,
    )


class AuthService:
    """Coordinates login throttling, scrypt credentials, SHA-256 sessions, and RBAC accounts."""

    def __init__(
        self,
        settings: Settings,
        *,
        repository: AuthRepository | None = None,
        audit_writer: AuditWriter | None = None,
    ) -> None:
        self._settings = settings
        self._repository: AuthRepository = repository or SqlAlchemyAuthRepository(settings)
        self._audit_writer: AuditWriter = audit_writer or (
            lambda record: persist_audit_log(self._settings, record)
        )

    def _record_audit(
        self,
        *,
        event_type: str,
        actor_id: str,
        resource_id: str | None,
        outcome: str,
        details: Mapping[str, Any],
    ) -> bool:
        record = build_audit_log(
            event_type=event_type,
            actor_type="human" if actor_id != "anonymous" else "system",
            actor_id=actor_id,
            resource_type="auth_user",
            resource_id=resource_id,
            outcome=outcome,
            correlation_id=correlation_id_var.get(),
            details=details,
        )
        logger.info(
            "Auth audit event",
            extra={
                "extra_fields": {
                    "event_type": event_type,
                    "outcome": outcome,
                    **(record.details_json or {}),
                }
            },
        )
        return self._audit_writer(record)

    def resolve_session_principal(
        self,
        raw_cookie: str | None,
        *,
        now: datetime | None = None,
    ) -> tuple[AuthPrincipal, UserRecord] | None:
        if not raw_cookie or not raw_cookie.strip():
            return None
        current = ensure_utc(now) if now is not None else datetime.now(UTC)
        digest = hash_session_credential(raw_cookie.strip())
        resolved = self._repository.get_active_session_with_user(token_hash=digest, now=current)
        if resolved is None:
            return None
        session_rec, user_rec = resolved
        principal = AuthPrincipal(
            user_id=user_rec.id,
            username=user_rec.username,
            role=cast(Role, user_rec.role),
            auth_mode="session",
            session_id=session_rec.id,
        )
        return principal, user_rec

    def get_principal_for_request(
        self,
        raw_cookie: str | None,
        *,
        now: datetime | None = None,
    ) -> AuthPrincipal:
        if raw_cookie and raw_cookie.strip():
            try:
                resolved = self.resolve_session_principal(raw_cookie, now=now)
            except AppError:
                if is_auth_required(self._settings):
                    raise
                resolved = None
            if resolved is not None:
                return resolved[0]
            if is_auth_required(self._settings):
                raise AppError(
                    code="authentication_required",
                    status_code=401,
                    message="Session is invalid or expired. Please sign in again.",
                )

        if is_auth_required(self._settings):
            raise AppError(
                code="authentication_required",
                status_code=401,
                message="Authentication is required to access this endpoint.",
            )

        return AuthPrincipal(
            user_id="local-owner",
            username="local-owner",
            role="admin",
            auth_mode="local_loopback",
            session_id=None,
        )

    def get_auth_me(self, raw_cookie: str | None) -> AuthMeResponse:
        required = is_auth_required(self._settings)
        resolved: tuple[AuthPrincipal, UserRecord] | None = None
        if raw_cookie and raw_cookie.strip():
            try:
                resolved = self.resolve_session_principal(raw_cookie)
            except AppError:
                resolved = None

        if resolved is not None:
            _, user_rec = resolved
            return AuthMeResponse(
                deployment_profile=self._settings.agentforge_deployment_profile,
                auth_required=required,
                authenticated=True,
                auth_mode="session",
                cookie_secure=self._settings.effective_cookie_secure,
                user=_to_user_response(user_rec),
                correlation_id=correlation_id_var.get(),
            )

        if not required:
            return AuthMeResponse(
                deployment_profile=self._settings.agentforge_deployment_profile,
                auth_required=False,
                authenticated=False,
                auth_mode="local_loopback",
                cookie_secure=self._settings.effective_cookie_secure,
                user=None,
                correlation_id=correlation_id_var.get(),
            )

        return AuthMeResponse(
            deployment_profile=self._settings.agentforge_deployment_profile,
            auth_required=True,
            authenticated=False,
            auth_mode="anonymous",
            cookie_secure=self._settings.effective_cookie_secure,
            user=None,
            correlation_id=correlation_id_var.get(),
        )

    def login(
        self,
        payload: LoginRequest,
        *,
        ip_address: str,
        user_agent: str | None,
        now: datetime | None = None,
    ) -> tuple[UserRecord, str, datetime]:
        current = ensure_utc(now) if now is not None else datetime.now(UTC)
        username_norm = payload.username.strip().lower()[:64]
        safe_ip = (ip_address or "unknown").strip()[:64]

        window_start = current - timedelta(minutes=self._settings.agentforge_auth_ip_window_minutes)
        recent_ip_fails = self._repository.count_recent_failed_attempts(
            ip_address=safe_ip,
            since=window_start,
        )
        if recent_ip_fails >= self._settings.agentforge_auth_ip_max_attempts:
            self._record_audit(
                event_type="auth.login_rate_limited",
                actor_id="anonymous",
                resource_id=username_norm,
                outcome="denied",
                details={"ip_address": safe_ip, "reason": "ip_rate_limit"},
            )
            raise AppError(
                code="auth_rate_limited",
                status_code=429,
                message="Too many failed login attempts from this address. Try again later.",
            )

        user = self._repository.get_user_by_username(username_norm)
        if user is None:
            consume_dummy_verification(payload.password)
            self._repository.record_login_attempt(
                ip_address=safe_ip,
                username_norm=username_norm,
                succeeded=False,
                attempted_at=current,
            )
            self._record_audit(
                event_type="auth.login_failed",
                actor_id="anonymous",
                resource_id=None,
                outcome="denied",
                details={"username": username_norm, "ip_address": safe_ip, "reason": "bad_creds"},
            )
            raise AppError(
                code="invalid_credentials",
                status_code=401,
                message="Invalid username or password.",
            )

        if user.locked_until is not None and ensure_utc(user.locked_until) > current:
            self._record_audit(
                event_type="auth.login_locked",
                actor_id="anonymous",
                resource_id=user.id,
                outcome="denied",
                details={"username": user.username, "ip_address": safe_ip, "reason": "locked"},
            )
            raise AppError(
                code="account_locked",
                status_code=429,
                message="Account is temporarily locked due to repeated failed login attempts.",
            )

        if not user.is_active or not verify_password(payload.password, user.password_hash):
            self._repository.record_login_attempt(
                ip_address=safe_ip,
                username_norm=username_norm,
                succeeded=False,
                attempted_at=current,
            )
            user.failed_login_count += 1
            if user.failed_login_count >= self._settings.agentforge_auth_max_failed_attempts:
                user.locked_until = current + timedelta(
                    minutes=self._settings.agentforge_auth_lockout_minutes
                )
            self._repository.update_user(user)
            self._record_audit(
                event_type="auth.login_failed",
                actor_id="anonymous",
                resource_id=user.id,
                outcome="denied",
                details={
                    "username": user.username,
                    "ip_address": safe_ip,
                    "reason": "inactive" if not user.is_active else "bad_creds",
                    "locked": user.locked_until is not None
                    and ensure_utc(user.locked_until) > current,
                },
            )
            raise AppError(
                code="invalid_credentials",
                status_code=401,
                message="Invalid username or password.",
            )

        user.failed_login_count = 0
        user.locked_until = None
        user.last_login_at = current
        user = self._repository.update_user(user)

        self._repository.record_login_attempt(
            ip_address=safe_ip,
            username_norm=username_norm,
            succeeded=True,
            attempted_at=current,
        )

        raw_cookie, digest = generate_session_credential()
        expires_at = current + timedelta(hours=self._settings.agentforge_auth_session_ttl_hours)
        self._repository.create_session(
            AuthSessionRecord(
                user_id=user.id,
                token_hash=digest,
                ip_address=safe_ip,
                user_agent=(user_agent or "")[:255] or None,
                created_at=current,
                last_seen_at=current,
                expires_at=expires_at,
                revoked_at=None,
            )
        )
        self._record_audit(
            event_type="auth.login_succeeded",
            actor_id=user.username,
            resource_id=user.id,
            outcome="ok",
            details={"role": user.role, "ip_address": safe_ip},
        )
        return user, raw_cookie, expires_at

    def logout(self, raw_cookie: str | None) -> bool:
        if not raw_cookie or not raw_cookie.strip():
            return False
        digest = hash_session_credential(raw_cookie.strip())
        revoked = self._repository.revoke_session_by_hash(
            token_hash=digest,
            revoked_at=datetime.now(UTC),
        )
        if revoked:
            self._record_audit(
                event_type="auth.logout",
                actor_id="session-user",
                resource_id=None,
                outcome="ok",
                details={"revoked": True},
            )
        return revoked

    def logout_all(self, principal: AuthPrincipal) -> int:
        if principal.auth_mode != "session":
            return 0
        count = self._repository.revoke_all_user_sessions(
            user_id=principal.user_id,
            revoked_at=datetime.now(UTC),
        )
        self._record_audit(
            event_type="auth.logout_all",
            actor_id=principal.username,
            resource_id=principal.user_id,
            outcome="ok",
            details={"sessions_revoked": count},
        )
        return count

    def list_users(self) -> UserListResponse:
        users = self._repository.list_users()
        return UserListResponse(
            users=[_to_user_response(u) for u in users],
            correlation_id=correlation_id_var.get(),
        )

    def create_user(self, payload: UserCreateRequest, *, actor: AuthPrincipal) -> AuthUserResponse:
        username = normalize_username(payload.username)
        validated_pw = validate_password_strength(payload.password)
        record = UserRecord(
            username=username,
            display_name=payload.display_name.strip(),
            password_hash=hash_password(validated_pw),
            role=payload.role,
            is_active=True,
            failed_login_count=0,
            locked_until=None,
        )
        created = self._repository.create_user(record)
        self._record_audit(
            event_type="auth.user_created",
            actor_id=actor.username,
            resource_id=created.id,
            outcome="ok",
            details={"username": created.username, "role": created.role},
        )
        return _to_user_response(created)

    def update_user(
        self,
        user_id: str,
        payload: UserUpdateRequest,
        *,
        actor: AuthPrincipal,
    ) -> AuthUserResponse:
        existing = self._repository.get_user_by_id(user_id)
        if existing is None:
            raise AppError(
                code="user_not_found",
                status_code=404,
                message="User account was not found.",
            )

        if existing.id == actor.user_id and (
            payload.is_active is False or (payload.role is not None and payload.role != "admin")
        ):
            raise AppError(
                code="self_lockout_blocked",
                status_code=400,
                message="Admins cannot deactivate or demote their own active account.",
            )

        revoke_sessions = False
        if payload.display_name is not None:
            existing.display_name = payload.display_name.strip()
        if payload.role is not None:
            existing.role = payload.role
        if payload.is_active is not None:
            existing.is_active = payload.is_active
            if not payload.is_active:
                revoke_sessions = True
        if payload.new_password is not None:
            validated_pw = validate_password_strength(payload.new_password)
            existing.password_hash = hash_password(validated_pw)
            existing.failed_login_count = 0
            existing.locked_until = None
            revoke_sessions = True

        updated = self._repository.update_user(existing)
        if revoke_sessions:
            self._repository.revoke_all_user_sessions(
                user_id=updated.id,
                revoked_at=datetime.now(UTC),
            )
        self._record_audit(
            event_type="auth.user_updated",
            actor_id=actor.username,
            resource_id=updated.id,
            outcome="ok",
            details={
                "username": updated.username,
                "role": updated.role,
                "is_active": updated.is_active,
                "sessions_revoked": revoke_sessions,
            },
        )
        return _to_user_response(updated)

    def bootstrap_admin(
        self, *, username: str, display_name: str, password: str
    ) -> tuple[bool, str]:
        normalized = normalize_username(username)
        existing = self._repository.get_user_by_username(normalized)
        if existing is not None:
            return False, f"User '{normalized}' already exists (role={existing.role})."
        validated_pw = validate_password_strength(password)
        created = self._repository.create_user(
            UserRecord(
                username=normalized,
                display_name=display_name.strip() or normalized,
                password_hash=hash_password(validated_pw),
                role="admin",
                is_active=True,
                failed_login_count=0,
                locked_until=None,
            )
        )
        self._record_audit(
            event_type="auth.admin_bootstrapped",
            actor_id="cli-bootstrap",
            resource_id=created.id,
            outcome="ok",
            details={"username": created.username, "role": created.role},
        )
        return True, f"Created admin user '{created.username}' (id={created.id})."
