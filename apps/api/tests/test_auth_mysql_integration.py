"""MySQL 8.4 integration tests for SqlAlchemyAuthRepository (0004 schema)."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text

from agentforge_api.core.config import get_settings
from agentforge_api.core.database import get_db_session, reset_engine
from agentforge_api.core.errors import AppError
from agentforge_api.modules.auth.models import AuthSessionRecord, UserRecord
from agentforge_api.modules.auth.repository import SqlAlchemyAuthRepository
from agentforge_api.modules.auth.security import generate_session_credential, hash_password


@pytest.mark.mysql_integration
def test_auth_repository_users_sessions_and_throttling_roundtrip() -> None:
    settings = get_settings()
    if not settings.mysql_password.get_secret_value().strip():
        pytest.fail("MYSQL_PASSWORD is not configured; cannot run mysql_integration tests.")

    reset_engine()
    repo = SqlAlchemyAuthRepository(settings)
    suffix = uuid4().hex[:8]
    username = f"it_auth_{suffix}"
    ip_addr = f"198.51.100.{int(suffix[:2], 16) % 250}"
    now = datetime.now(UTC)
    created_user_id: str | None = None

    try:
        user = repo.create_user(
            UserRecord(
                username=username,
                display_name="Integration Auth User",
                password_hash=hash_password("Integration-Pass-" + suffix),
                role="operator",
                is_active=True,
                failed_login_count=0,
            )
        )
        created_user_id = user.id

        with pytest.raises(AppError) as conflict_exc:
            repo.create_user(
                UserRecord(
                    username=username,
                    display_name="Duplicate",
                    password_hash=hash_password("Integration-Pass-" + suffix),
                    role="viewer",
                    is_active=True,
                )
            )
        assert conflict_exc.value.status_code == 409
        assert conflict_exc.value.code == "username_conflict"

        assert repo.get_user_by_id(user.id) is not None
        fetched = repo.get_user_by_username(username)
        assert fetched is not None
        assert fetched.role == "operator"
        assert any(u.id == user.id for u in repo.list_users())

        fetched.failed_login_count = 2
        updated = repo.update_user(fetched)
        assert updated.failed_login_count == 2

        repo.record_login_attempt(
            ip_address=ip_addr,
            username_norm=username,
            succeeded=False,
            attempted_at=now,
        )
        repo.record_login_attempt(
            ip_address=ip_addr,
            username_norm=username,
            succeeded=True,
            attempted_at=now,
        )
        assert (
            repo.count_recent_failed_attempts(
                ip_address=ip_addr,
                since=now - timedelta(minutes=5),
            )
            == 1
        )

        _raw_1, hash_1 = generate_session_credential()
        _raw_2, hash_2 = generate_session_credential()
        repo.create_session(
            AuthSessionRecord(
                user_id=user.id,
                token_hash=hash_1,
                ip_address=ip_addr,
                user_agent="pytest-it",
                created_at=now,
                last_seen_at=now,
                expires_at=now + timedelta(hours=1),
            )
        )
        repo.create_session(
            AuthSessionRecord(
                user_id=user.id,
                token_hash=hash_2,
                ip_address=ip_addr,
                user_agent="pytest-it-2",
                created_at=now,
                last_seen_at=now,
                expires_at=now + timedelta(hours=1),
            )
        )

        resolved = repo.get_active_session_with_user(token_hash=hash_1, now=now)
        assert resolved is not None
        assert resolved[1].username == username

        assert repo.revoke_session_by_hash(token_hash=hash_1, revoked_at=now) is True
        assert repo.get_active_session_with_user(token_hash=hash_1, now=now) is None
        assert repo.revoke_all_user_sessions(user_id=user.id, revoked_at=now) == 1
        assert repo.get_active_session_with_user(token_hash=hash_2, now=now) is None
    finally:
        gen = get_db_session()
        session = next(gen)
        try:
            session.execute(
                text("DELETE FROM auth_login_attempts WHERE username_norm = :u"),
                {"u": username},
            )
            if created_user_id is not None:
                session.execute(
                    text("DELETE FROM users WHERE id = :id"),
                    {"id": created_user_id},
                )
            session.commit()
        finally:
            gen.close()
            reset_engine()
