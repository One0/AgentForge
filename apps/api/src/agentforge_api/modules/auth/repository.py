"""SQLAlchemy 2 persistence for users, SHA-256 sessions, and login throttling."""

import logging
from collections.abc import Callable, Generator
from datetime import UTC, datetime
from typing import Any, Protocol, cast

from sqlalchemy import func, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from agentforge_api.core.config import Settings
from agentforge_api.core.database import get_db_session
from agentforge_api.core.errors import AppError
from agentforge_api.modules.auth.models import (
    AuthLoginAttemptRecord,
    AuthSessionRecord,
    UserRecord,
)

logger = logging.getLogger("agentforge_api.auth.repository")

SessionGeneratorFactory = Callable[[], Generator[Session]]


def ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


class AuthRepository(Protocol):
    def get_user_by_id(self, user_id: str) -> UserRecord | None: ...

    def get_user_by_username(self, username: str) -> UserRecord | None: ...

    def list_users(self) -> list[UserRecord]: ...

    def create_user(self, record: UserRecord) -> UserRecord: ...

    def update_user(self, record: UserRecord) -> UserRecord: ...

    def record_login_attempt(
        self,
        *,
        ip_address: str,
        username_norm: str,
        succeeded: bool,
        attempted_at: datetime,
    ) -> None: ...

    def count_recent_failed_attempts(
        self,
        *,
        ip_address: str,
        since: datetime,
    ) -> int: ...

    def create_session(self, record: AuthSessionRecord) -> AuthSessionRecord: ...

    def get_active_session_with_user(
        self,
        *,
        token_hash: str,
        now: datetime,
    ) -> tuple[AuthSessionRecord, UserRecord] | None: ...

    def revoke_session_by_hash(self, *, token_hash: str, revoked_at: datetime) -> bool: ...

    def revoke_all_user_sessions(self, *, user_id: str, revoked_at: datetime) -> int: ...


class SqlAlchemyAuthRepository:
    """MySQL 8.4 backed repository for auth accounts, sessions, and login throttling."""

    def __init__(
        self,
        settings: Settings,
        *,
        session_factory: SessionGeneratorFactory | None = None,
    ) -> None:
        self._settings = settings
        self._session_factory: SessionGeneratorFactory = session_factory or get_db_session

    def _open_session(self) -> Generator[Session]:
        if not self._settings.mysql_password.get_secret_value().strip():
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Database password is not configured for authentication storage.",
            )
        return self._session_factory()

    def get_user_by_id(self, user_id: str) -> UserRecord | None:
        gen = self._open_session()
        session = next(gen)
        try:
            return session.scalars(select(UserRecord).where(UserRecord.id == user_id)).first()
        except SQLAlchemyError as exc:
            logger.warning("Failed to fetch user by id")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Authentication database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def get_user_by_username(self, username: str) -> UserRecord | None:
        gen = self._open_session()
        session = next(gen)
        try:
            return session.scalars(
                select(UserRecord).where(UserRecord.username == username)
            ).first()
        except SQLAlchemyError as exc:
            logger.warning("Failed to fetch user by username")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Authentication database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def list_users(self) -> list[UserRecord]:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = select(UserRecord).order_by(UserRecord.username.asc())
            return list(session.scalars(stmt).all())
        except SQLAlchemyError as exc:
            logger.warning("Failed to list users")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Authentication database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def create_user(self, record: UserRecord) -> UserRecord:
        gen = self._open_session()
        session = next(gen)
        try:
            session.add(record)
            session.commit()
            session.refresh(record)
            return record
        except IntegrityError as exc:
            session.rollback()
            raise AppError(
                code="username_conflict",
                status_code=409,
                message=f"User '{record.username}' already exists.",
            ) from exc
        except SQLAlchemyError as exc:
            session.rollback()
            logger.warning("Failed to create user")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Authentication database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def update_user(self, record: UserRecord) -> UserRecord:
        gen = self._open_session()
        session = next(gen)
        try:
            merged = session.merge(record)
            session.commit()
            session.refresh(merged)
            return merged
        except IntegrityError as exc:
            session.rollback()
            raise AppError(
                code="username_conflict",
                status_code=409,
                message=f"User '{record.username}' already exists.",
            ) from exc
        except SQLAlchemyError as exc:
            session.rollback()
            logger.warning("Failed to update user")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Authentication database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def record_login_attempt(
        self,
        *,
        ip_address: str,
        username_norm: str,
        succeeded: bool,
        attempted_at: datetime,
    ) -> None:
        gen = self._open_session()
        session = next(gen)
        try:
            attempt = AuthLoginAttemptRecord(
                ip_address=ip_address[:64],
                username_norm=username_norm[:64],
                succeeded=succeeded,
                attempted_at=ensure_utc(attempted_at),
            )
            session.add(attempt)
            session.commit()
        except SQLAlchemyError as exc:
            session.rollback()
            logger.warning("Failed to record login attempt")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Authentication database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def count_recent_failed_attempts(self, *, ip_address: str, since: datetime) -> int:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = (
                select(func.count())
                .select_from(AuthLoginAttemptRecord)
                .where(
                    AuthLoginAttemptRecord.ip_address == ip_address[:64],
                    AuthLoginAttemptRecord.succeeded.is_(False),
                    AuthLoginAttemptRecord.attempted_at >= ensure_utc(since),
                )
            )
            return int(session.execute(stmt).scalar_one())
        except SQLAlchemyError as exc:
            logger.warning("Failed to count recent failed login attempts")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Authentication database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def create_session(self, record: AuthSessionRecord) -> AuthSessionRecord:
        gen = self._open_session()
        session = next(gen)
        try:
            session.add(record)
            session.commit()
            session.refresh(record)
            return record
        except SQLAlchemyError as exc:
            session.rollback()
            logger.warning("Failed to create auth session")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Authentication database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def get_active_session_with_user(
        self,
        *,
        token_hash: str,
        now: datetime,
    ) -> tuple[AuthSessionRecord, UserRecord] | None:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = (
                select(AuthSessionRecord, UserRecord)
                .join(UserRecord, AuthSessionRecord.user_id == UserRecord.id)
                .where(
                    AuthSessionRecord.token_hash == token_hash,
                    AuthSessionRecord.revoked_at.is_(None),
                    AuthSessionRecord.expires_at > ensure_utc(now),
                    UserRecord.is_active.is_(True),
                )
            )
            row = session.execute(stmt).first()
            if row is None:
                return None
            return row[0], row[1]
        except SQLAlchemyError as exc:
            logger.warning("Failed to resolve active auth session")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Authentication database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def revoke_session_by_hash(self, *, token_hash: str, revoked_at: datetime) -> bool:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = (
                update(AuthSessionRecord)
                .where(
                    AuthSessionRecord.token_hash == token_hash,
                    AuthSessionRecord.revoked_at.is_(None),
                )
                .values(revoked_at=ensure_utc(revoked_at))
            )
            result = cast(CursorResult[Any], session.execute(stmt))
            session.commit()
            return bool(result.rowcount and result.rowcount > 0)
        except SQLAlchemyError as exc:
            session.rollback()
            logger.warning("Failed to revoke auth session")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Authentication database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def revoke_all_user_sessions(self, *, user_id: str, revoked_at: datetime) -> int:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = (
                update(AuthSessionRecord)
                .where(
                    AuthSessionRecord.user_id == user_id,
                    AuthSessionRecord.revoked_at.is_(None),
                )
                .values(revoked_at=ensure_utc(revoked_at))
            )
            result = cast(CursorResult[Any], session.execute(stmt))
            session.commit()
            return int(result.rowcount or 0)
        except SQLAlchemyError as exc:
            session.rollback()
            logger.warning("Failed to revoke all user sessions")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Authentication database is currently unavailable.",
            ) from exc
        finally:
            gen.close()
