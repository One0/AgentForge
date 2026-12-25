"""Repository protocol and SQLAlchemy 2 persistence for Agent Studio."""

import logging
from collections.abc import Callable, Generator
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from agentforge_api.core.config import Settings
from agentforge_api.core.database import get_db_session
from agentforge_api.core.errors import AppError
from agentforge_api.modules.agents.models import AgentRecord, AgentRunRecord

logger = logging.getLogger("agentforge_api.agents")

SessionGeneratorFactory = Callable[[], Generator[Session]]


class AgentRepository(Protocol):
    """Storage contract for Agent Studio records."""

    def list_agents(self) -> list[AgentRecord]: ...

    def get_by_slug(self, slug: str) -> AgentRecord | None: ...

    def create(self, record: AgentRecord) -> AgentRecord: ...

    def update(self, record: AgentRecord) -> AgentRecord: ...

    def delete(self, slug: str) -> bool: ...

    def create_run(self, record: AgentRunRecord) -> bool: ...

    def list_runs(self, agent_id: str, limit: int) -> list[AgentRunRecord]: ...


class SqlAlchemyAgentRepository:
    """MySQL 8.4 backed repository using runtime Settings and safe session cleanup."""

    def __init__(
        self,
        settings: Settings,
        *,
        session_factory: SessionGeneratorFactory | None = None,
    ) -> None:
        self._settings = settings
        self._session_factory: SessionGeneratorFactory = session_factory or get_db_session

    def _has_db_password(self) -> bool:
        return bool(self._settings.mysql_password.get_secret_value().strip())

    def _open_session(self) -> Generator[Session]:
        if not self._has_db_password():
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Database password is not configured for Agent Studio storage.",
            )
        return self._session_factory()

    def list_agents(self) -> list[AgentRecord]:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = select(AgentRecord).order_by(AgentRecord.created_at.desc())
            return list(session.scalars(stmt).all())
        except SQLAlchemyError as exc:
            logger.warning("Failed to list agents from MySQL")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Agent Studio database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def get_by_slug(self, slug: str) -> AgentRecord | None:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = select(AgentRecord).where(AgentRecord.slug == slug)
            return session.scalars(stmt).first()
        except SQLAlchemyError as exc:
            logger.warning("Failed to read agent from MySQL")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Agent Studio database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def create(self, record: AgentRecord) -> AgentRecord:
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
                code="agent_slug_conflict",
                status_code=409,
                message=f"An agent with slug '{record.slug}' already exists.",
            ) from exc
        except SQLAlchemyError as exc:
            session.rollback()
            logger.warning("Failed to create agent in MySQL")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Agent Studio database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def update(self, record: AgentRecord) -> AgentRecord:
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
                code="agent_slug_conflict",
                status_code=409,
                message=f"An agent with slug '{record.slug}' already exists.",
            ) from exc
        except SQLAlchemyError as exc:
            session.rollback()
            logger.warning("Failed to update agent in MySQL")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Agent Studio database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def delete(self, slug: str) -> bool:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = select(AgentRecord).where(AgentRecord.slug == slug)
            existing = session.scalars(stmt).first()
            if existing is None:
                return False
            session.delete(existing)
            session.commit()
            return True
        except SQLAlchemyError as exc:
            session.rollback()
            logger.warning("Failed to delete agent from MySQL")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Agent Studio database is currently unavailable.",
            ) from exc
        finally:
            gen.close()

    def create_run(self, record: AgentRunRecord) -> bool:
        if not self._has_db_password():
            return False
        gen = self._session_factory()
        session = next(gen)
        try:
            session.add(record)
            session.commit()
            return True
        except SQLAlchemyError:
            session.rollback()
            logger.warning("Failed to persist agent dry-run record to MySQL")
            return False
        finally:
            gen.close()

    def list_runs(self, agent_id: str, limit: int) -> list[AgentRunRecord]:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = (
                select(AgentRunRecord)
                .where(AgentRunRecord.agent_id == agent_id)
                .order_by(AgentRunRecord.created_at.desc())
                .limit(limit)
            )
            return list(session.scalars(stmt).all())
        except SQLAlchemyError as exc:
            logger.warning("Failed to list agent runs from MySQL")
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Agent Studio database is currently unavailable.",
            ) from exc
        finally:
            gen.close()
