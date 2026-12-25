"""Unit tests for Auth/RBAC, scrypt hashing, CSRF origin checks, rate limiting, and sessions."""

from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.main import create_app
from agentforge_api.modules.audit.models import AuditLogRecord
from agentforge_api.modules.auth import repository as auth_repo_mod
from agentforge_api.modules.auth.models import AuthSessionRecord, UserRecord
from agentforge_api.modules.auth.policy import (
    AuthPrincipal,
    resolve_required_role,
    verify_csrf_origin,
)
from agentforge_api.modules.auth.router import get_auth_service
from agentforge_api.modules.auth.schemas import LoginRequest, UserCreateRequest, UserUpdateRequest
from agentforge_api.modules.auth.security import (
    consume_dummy_verification,
    generate_session_credential,
    hash_password,
    hash_session_credential,
    normalize_username,
    validate_password_strength,
    verify_password,
)
from agentforge_api.modules.auth.service import AuthService


class _InMemoryAuthRepo:
    def __init__(self) -> None:
        self.users: dict[str, UserRecord] = {}
        self.sessions: dict[str, AuthSessionRecord] = {}
        self.attempts: list[tuple[str, str, bool, datetime]] = []

    def get_user_by_id(self, user_id: str) -> UserRecord | None:
        return self.users.get(user_id)

    def get_user_by_username(self, username: str) -> UserRecord | None:
        for user in self.users.values():
            if user.username == username:
                return user
        return None

    def list_users(self) -> list[UserRecord]:
        return sorted(self.users.values(), key=lambda u: u.username)

    def create_user(self, record: UserRecord) -> UserRecord:
        if self.get_user_by_username(record.username) is not None:
            raise AppError(code="username_conflict", status_code=409, message="Exists.")
        record.id = record.id or str(uuid4())
        now = datetime.now(UTC)
        record.created_at = now
        record.updated_at = now
        self.users[record.id] = record
        return record

    def update_user(self, record: UserRecord) -> UserRecord:
        record.updated_at = datetime.now(UTC)
        self.users[record.id] = record
        return record

    def record_login_attempt(
        self,
        *,
        ip_address: str,
        username_norm: str,
        succeeded: bool,
        attempted_at: datetime,
    ) -> None:
        self.attempts.append((ip_address, username_norm, succeeded, attempted_at))

    def count_recent_failed_attempts(self, *, ip_address: str, since: datetime) -> int:
        return sum(
            1 for ip, _u, ok, ts in self.attempts if ip == ip_address and not ok and ts >= since
        )

    def create_session(self, record: AuthSessionRecord) -> AuthSessionRecord:
        record.id = record.id or str(uuid4())
        self.sessions[record.token_hash] = record
        return record

    def get_active_session_with_user(
        self,
        *,
        token_hash: str,
        now: datetime,
    ) -> tuple[AuthSessionRecord, UserRecord] | None:
        sess = self.sessions.get(token_hash)
        if sess is None or sess.revoked_at is not None or sess.expires_at <= now:
            return None
        user = self.users.get(sess.user_id)
        if user is None or not user.is_active:
            return None
        return sess, user

    def revoke_session_by_hash(self, *, token_hash: str, revoked_at: datetime) -> bool:
        sess = self.sessions.get(token_hash)
        if sess is None or sess.revoked_at is not None:
            return False
        sess.revoked_at = revoked_at
        return True

    def revoke_all_user_sessions(self, *, user_id: str, revoked_at: datetime) -> int:
        count = 0
        for sess in self.sessions.values():
            if sess.user_id == user_id and sess.revoked_at is None:
                sess.revoked_at = revoked_at
                count += 1
        return count


def _make_settings(*, cloud: bool = False, local_required: bool = False) -> Settings:
    if cloud:
        return Settings(
            _env_file=None,
            agentforge_deployment_profile="cloud",
            agentforge_env="production",
            agentforge_web_origin="https://forge.example.com",
            agentforge_auth_max_failed_attempts=3,
            agentforge_auth_ip_max_attempts=10,
        )
    return Settings(
        _env_file=None,
        agentforge_deployment_profile="local",
        agentforge_env="development",
        agentforge_auth_required_in_local=local_required,
        agentforge_auth_max_failed_attempts=3,
        agentforge_auth_ip_max_attempts=10,
    )


def test_config_cloud_production_forbids_insecure_cookie() -> None:
    with pytest.raises(ValidationError, match="Secure"):
        Settings(
            _env_file=None,
            agentforge_deployment_profile="cloud",
            agentforge_env="production",
            agentforge_web_origin="https://forge.example.com",
            agentforge_auth_cookie_secure=False,
        )
    with pytest.raises(ValidationError, match="COOKIE_NAME"):
        Settings(_env_file=None, agentforge_auth_cookie_name="bad cookie!")
    cloud = _make_settings(cloud=True)
    assert cloud.effective_cookie_secure is True
    local = _make_settings(cloud=False)
    assert local.effective_cookie_secure is False


def test_scrypt_password_and_session_credential_helpers() -> None:
    assert normalize_username("  Owner_01 ") == "owner_01"
    with pytest.raises(AppError):
        normalize_username("x")
    with pytest.raises(AppError):
        validate_password_strength("short")
    with pytest.raises(AppError):
        validate_password_strength(" " * 14)

    synthetic_pw = "CorrectHorse-" + "BatteryStaple-99"
    hashed = hash_password(synthetic_pw)
    assert hashed.startswith("scrypt$")
    assert synthetic_pw not in hashed
    assert verify_password(synthetic_pw, hashed) is True
    assert verify_password("wrong-value-1234", hashed) is False
    assert verify_password(synthetic_pw, "invalid-hash") is False
    assert verify_password(synthetic_pw, "scrypt$10$8$1$aa$bb") is False
    consume_dummy_verification("unknown-user-pw")

    raw, digest = generate_session_credential()
    assert raw != digest
    assert hash_session_credential(raw) == digest


def test_rbac_policy_matrix_and_csrf_origin_guard() -> None:
    assert resolve_required_role("GET", "/api/v1/system/status") == "viewer"
    assert resolve_required_role("GET", "/api/v1/audit-logs") == "viewer"
    assert resolve_required_role("GET", "/api/v1/models/budget-status") == "viewer"
    assert resolve_required_role("POST", "/api/v1/providers/demo/test") == "operator"
    assert resolve_required_role("POST", "/api/v1/models/generate") == "operator"
    assert resolve_required_role("POST", "/api/v1/agents/reviewer/dry-run") == "operator"
    assert resolve_required_role("POST", "/api/v1/agents") == "admin"
    assert resolve_required_role("POST", "/api/v1/approvals/abc/decide") == "admin"
    assert resolve_required_role("POST", "/api/v1/workflows") == "admin"
    assert resolve_required_role("DELETE", "/api/v1/workflows/my-wf") == "admin"
    assert resolve_required_role("POST", "/api/v1/workflows/my-wf/runs") == "operator"
    assert resolve_required_role("POST", "/api/v1/workflow-runs/r1/cancel") == "operator"
    assert resolve_required_role("POST", "/api/v1/workflows/my-wf/extra") == "admin"
    assert resolve_required_role("POST", "/api/v1/unmapped-future-route") == "admin"

    allowed = ["https://forge.example.com"]
    verify_csrf_origin(
        method="GET",
        origin_header="https://evil.example",
        referer_header=None,
        allowed_origins=allowed,
    )
    verify_csrf_origin(
        method="POST",
        origin_header="https://forge.example.com",
        referer_header=None,
        allowed_origins=allowed,
    )
    verify_csrf_origin(
        method="POST",
        origin_header=None,
        referer_header=None,
        allowed_origins=allowed,
    )
    with pytest.raises(AppError) as bad_origin:
        verify_csrf_origin(
            method="POST",
            origin_header="https://evil.example",
            referer_header=None,
            allowed_origins=allowed,
        )
    assert bad_origin.value.code == "csrf_origin_denied"
    with pytest.raises(AppError):
        verify_csrf_origin(
            method="POST",
            origin_header="null",
            referer_header=None,
            allowed_origins=allowed,
        )
    with pytest.raises(AppError):
        verify_csrf_origin(
            method="DELETE",
            origin_header=None,
            referer_header="https://evil.example/page",
            allowed_origins=allowed,
        )


def test_cloud_auth_flow_rbac_csrf_lockout_and_local_mode() -> None:
    repo = _InMemoryAuthRepo()
    audits: list[AuditLogRecord] = []

    def record_audit(rec: AuditLogRecord) -> bool:
        audits.append(rec)
        return True

    cloud_settings = _make_settings(cloud=True)
    service = AuthService(cloud_settings, repository=repo, audit_writer=record_audit)

    admin_pw = "Admin-Pass-" + "StrongValue-42"
    viewer_pw = "Viewer-Pass-" + "StrongValue-42"
    created, msg = service.bootstrap_admin(
        username="owner",
        display_name="Owner",
        password=admin_pw,
    )
    assert created is True
    assert "Created admin user" in msg
    dup, _ = service.bootstrap_admin(username="owner", display_name="Owner", password=admin_pw)
    assert dup is False

    app = create_app(cloud_settings)
    app.dependency_overrides[get_auth_service] = lambda: service
    client = TestClient(app, base_url="https://forge.example.com")

    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/system/status").status_code == 401
    assert client.get("/api/v1/audit-logs").status_code == 401

    me_anon = client.get("/api/v1/auth/me")
    assert me_anon.status_code == 200
    assert me_anon.json()["authenticated"] is False
    assert me_anon.json()["auth_required"] is True

    csrf_login = client.post(
        "/api/v1/auth/login",
        json={"username": "owner", "password": admin_pw},
        headers={"Origin": "https://evil.example"},
    )
    assert csrf_login.status_code == 403

    bad_user = client.post(
        "/api/v1/auth/login",
        json={"username": "ghost", "password": "wrong-password-123"},
    )
    assert bad_user.status_code == 401

    login_ok = client.post(
        "/api/v1/auth/login",
        json={"username": "owner", "password": admin_pw},
        headers={"Origin": "https://forge.example.com"},
    )
    assert login_ok.status_code == 200
    assert "HttpOnly" in login_ok.headers["set-cookie"]
    assert "Secure" in login_ok.headers["set-cookie"]
    assert login_ok.json()["user"]["role"] == "admin"

    assert client.get("/api/v1/auth/me").json()["authenticated"] is True
    assert client.get("/api/v1/system/status").status_code == 200

    viewer_res = client.post(
        "/api/v1/auth/users",
        json={
            "username": "readonly",
            "display_name": "Viewer User",
            "password": viewer_pw,
            "role": "viewer",
        },
        headers={"Origin": "https://forge.example.com"},
    )
    assert viewer_res.status_code == 201
    viewer_id = viewer_res.json()["id"]
    admin_id = login_ok.json()["user"]["id"]

    self_demote = client.patch(
        f"/api/v1/auth/users/{admin_id}",
        json={"role": "viewer"},
        headers={"Origin": "https://forge.example.com"},
    )
    assert self_demote.status_code == 400
    assert self_demote.json()["error"]["code"] == "self_lockout_blocked"

    assert client.get("/api/v1/auth/users").status_code == 200
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/system/status").status_code == 401

    v_login = client.post(
        "/api/v1/auth/login",
        json={"username": "readonly", "password": viewer_pw},
    )
    assert v_login.status_code == 200
    assert client.get("/api/v1/system/status").status_code == 200
    assert client.post("/api/v1/providers/demo/test").status_code == 403
    assert client.get("/api/v1/auth/users").status_code == 403
    assert client.post("/api/v1/auth/logout-all").status_code == 200
    assert client.get("/api/v1/system/status").status_code == 401

    admin_principal = AuthPrincipal(
        user_id=admin_id,
        username="owner",
        role="admin",
        auth_mode="session",
        session_id="s1",
    )
    service.update_user(viewer_id, UserUpdateRequest(is_active=False), actor=admin_principal)
    with pytest.raises(AppError) as inactive_exc:
        service.login(
            LoginRequest(username="readonly", password=viewer_pw),
            ip_address="198.51.100.1",
            user_agent="pytest",
        )
    assert inactive_exc.value.code == "invalid_credentials"

    now = datetime.now(UTC)
    for _ in range(3):
        with pytest.raises(AppError):
            service.login(
                LoginRequest(username="owner", password="wrong-password-999"),
                ip_address="198.51.100.2",
                user_agent="pytest",
                now=now,
            )
    with pytest.raises(AppError) as locked_exc:
        service.login(
            LoginRequest(username="owner", password=admin_pw),
            ip_address="198.51.100.2",
            user_agent="pytest",
            now=now + timedelta(seconds=10),
        )
    assert locked_exc.value.code == "account_locked"
    assert locked_exc.value.status_code == 429

    for _ in range(10):
        repo.record_login_attempt(
            ip_address="203.0.113.5",
            username_norm="owner",
            succeeded=False,
            attempted_at=now,
        )
    with pytest.raises(AppError) as ip_exc:
        service.login(
            LoginRequest(username="owner", password=admin_pw),
            ip_address="203.0.113.5",
            user_agent="pytest",
            now=now,
        )
    assert ip_exc.value.code == "auth_rate_limited"
    assert ip_exc.value.status_code == 429

    assert all(admin_pw not in str(rec.details_json) for rec in audits)
    assert all(viewer_pw not in str(rec.details_json) for rec in audits)

    local_settings = _make_settings(cloud=False, local_required=False)
    local_app = create_app(local_settings)
    local_app.dependency_overrides[get_auth_service] = lambda: AuthService(
        local_settings, repository=repo, audit_writer=record_audit
    )
    local_client = TestClient(local_app)
    assert local_client.get("/api/v1/system/status").status_code == 200
    assert local_client.get("/api/v1/auth/me").json()["auth_mode"] == "local_loopback"

    created_user = service.create_user(
        UserCreateRequest(
            username="op_one",
            display_name="Op One",
            password=viewer_pw,
            role="operator",
        ),
        actor=admin_principal,
    )
    assert created_user.role == "operator"


class _FakeExecResult:
    def __init__(self, *, scalar: Any = None, row: Any = None, rowcount: int = 0) -> None:
        self._scalar = scalar
        self._row = row
        self.rowcount = rowcount

    def scalar_one(self) -> Any:
        return self._scalar

    def first(self) -> Any:
        return self._row


class _FakeScalarResult:
    def __init__(self, items: list[Any]) -> None:
        self._items = items

    def first(self) -> Any:
        return self._items[0] if self._items else None

    def all(self) -> list[Any]:
        return list(self._items)


class _FakeSession:
    def __init__(self, raise_exc: Exception | None = None) -> None:
        self._raise_exc = raise_exc

    def scalars(self, _stmt: Any) -> _FakeScalarResult:
        if self._raise_exc is not None:
            raise self._raise_exc
        return _FakeScalarResult([])

    def execute(self, _stmt: Any) -> _FakeExecResult:
        if self._raise_exc is not None:
            raise self._raise_exc
        return _FakeExecResult(scalar=0, row=None, rowcount=0)

    def add(self, _obj: Any) -> None:
        if self._raise_exc is not None:
            raise self._raise_exc

    def merge(self, obj: Any) -> Any:
        if self._raise_exc is not None:
            raise self._raise_exc
        return obj

    def commit(self) -> None:
        if self._raise_exc is not None:
            raise self._raise_exc

    def refresh(self, _obj: Any) -> None:
        return None

    def rollback(self) -> None:
        return None


def test_auth_repository_error_mapping() -> None:
    no_pw = auth_repo_mod.SqlAlchemyAuthRepository(Settings(_env_file=None, mysql_password=""))
    with pytest.raises(AppError) as unconf:
        no_pw.list_users()
    assert unconf.value.code == "database_unavailable"

    def err_factory() -> Generator[_FakeSession]:
        yield _FakeSession(raise_exc=SQLAlchemyError("db error"))

    repo = auth_repo_mod.SqlAlchemyAuthRepository(
        Settings(_env_file=None, mysql_password="placeholder-test-val"),
        session_factory=err_factory,  # type: ignore[arg-type]
    )
    now = datetime.now(UTC)
    sample_user = UserRecord(
        id="u1",
        username="owner",
        display_name="Owner",
        password_hash="scrypt$16384$8$1$aa$bb",
        role="admin",
        is_active=True,
    )
    sample_sess = AuthSessionRecord(
        id="s1",
        user_id="u1",
        token_hash="a" * 64,
        expires_at=now + timedelta(hours=1),
    )

    for call in (
        lambda: repo.get_user_by_id("u1"),
        lambda: repo.get_user_by_username("owner"),
        lambda: repo.list_users(),
        lambda: repo.create_user(sample_user),
        lambda: repo.update_user(sample_user),
        lambda: repo.record_login_attempt(
            ip_address="127.0.0.1", username_norm="owner", succeeded=False, attempted_at=now
        ),
        lambda: repo.count_recent_failed_attempts(ip_address="127.0.0.1", since=now),
        lambda: repo.create_session(sample_sess),
        lambda: repo.get_active_session_with_user(token_hash="a" * 64, now=now),
        lambda: repo.revoke_session_by_hash(token_hash="a" * 64, revoked_at=now),
        lambda: repo.revoke_all_user_sessions(user_id="u1", revoked_at=now),
    ):
        with pytest.raises(AppError) as exc_info:
            call()
        assert exc_info.value.status_code == 503
        assert exc_info.value.code == "database_unavailable"
