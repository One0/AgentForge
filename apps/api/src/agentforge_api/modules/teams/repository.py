"""Repository protocol and SQLAlchemy 2 persistence for Agent Teams."""

import logging
from collections.abc import Callable, Generator, Sequence
from typing import Protocol

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from agentforge_api.core.config import Settings
from agentforge_api.core.database import get_db_session
from agentforge_api.core.errors import AppError
from agentforge_api.modules.agents.models import AgentRecord
from agentforge_api.modules.teams.models import (
    AgentTeamMemberRecord,
    AgentTeamRecord,
    AgentTeamRunRecord,
)

logger = logging.getLogger("agentforge_api.teams")

SessionGeneratorFactory = Callable[[], Generator[Session]]


class TeamRepository(Protocol):
    """Storage contract for Agent Teams records."""

    def list_teams(self) -> list[AgentTeamRecord]: ...

    def get_by_slug(self, slug: str) -> AgentTeamRecord | None: ...

    def list_members(self, team_id: str) -> list[AgentTeamMemberRecord]: ...

    def get_agents_by_slugs(self, slugs: Sequence[str]) -> dict[str, AgentRecord]: ...

    def get_agents_by_ids(self, agent_ids: Sequence[str]) -> dict[str, AgentRecord]: ...

    def create_team(
        self,
        team: AgentTeamRecord,
        members: Sequence[AgentTeamMemberRecord],
    ) -> AgentTeamRecord: ...

    def update_team(
        self,
        team: AgentTeamRecord,
        members: Sequence[AgentTeamMemberRecord] | None = None,
    ) -> AgentTeamRecord: ...

    def delete_team(self, slug: str) -> bool: ...

    def create_run(self, record: AgentTeamRunRecord) -> bool: ...

    def list_runs(self, team_id: str, limit: int) -> list[AgentTeamRunRecord]: ...


class SqlAlchemyTeamRepository:
    """MySQL 8.4 backed repository for Agent Teams using runtime Settings."""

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
                message="Database password is not configured for Agent Teams storage.",
            )
        return self._session_factory()

    def list_teams(self) -> list[AgentTeamRecord]:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = select(AgentTeamRecord).order_by(AgentTeamRecord.created_at.desc())
            return list(session.scalars(stmt).all())
        except SQLAlchemyError as exc:
            logger.error("Failed to list agent teams", exc_info=exc)
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Unable to read agent teams from the database.",
            ) from exc
        finally:
            gen.close()

    def get_by_slug(self, slug: str) -> AgentTeamRecord | None:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = select(AgentTeamRecord).where(AgentTeamRecord.slug == slug)
            return session.scalars(stmt).first()
        except SQLAlchemyError as exc:
            logger.error("Failed to load agent team by slug", exc_info=exc)
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Unable to load agent team from the database.",
            ) from exc
        finally:
            gen.close()

    def list_members(self, team_id: str) -> list[AgentTeamMemberRecord]:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = (
                select(AgentTeamMemberRecord)
                .where(AgentTeamMemberRecord.team_id == team_id)
                .order_by(AgentTeamMemberRecord.step_order.asc())
            )
            return list(session.scalars(stmt).all())
        except SQLAlchemyError as exc:
            logger.error("Failed to list agent team members", exc_info=exc)
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Unable to load agent team members from the database.",
            ) from exc
        finally:
            gen.close()

    def get_agents_by_slugs(self, slugs: Sequence[str]) -> dict[str, AgentRecord]:
        if not slugs:
            return {}
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = select(AgentRecord).where(AgentRecord.slug.in_(list(slugs)))
            return {agent.slug: agent for agent in session.scalars(stmt).all()}
        except SQLAlchemyError as exc:
            logger.error("Failed to resolve agents by slugs", exc_info=exc)
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Unable to resolve agents for team configuration.",
            ) from exc
        finally:
            gen.close()

    def get_agents_by_ids(self, agent_ids: Sequence[str]) -> dict[str, AgentRecord]:
        if not agent_ids:
            return {}
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = select(AgentRecord).where(AgentRecord.id.in_(list(agent_ids)))
            return {agent.id: agent for agent in session.scalars(stmt).all()}
        except SQLAlchemyError as exc:
            logger.error("Failed to resolve agents by ids", exc_info=exc)
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Unable to resolve agents for team roster.",
            ) from exc
        finally:
            gen.close()

    def create_team(
        self,
        team: AgentTeamRecord,
        members: Sequence[AgentTeamMemberRecord],
    ) -> AgentTeamRecord:
        gen = self._open_session()
        session = next(gen)
        try:
            session.add(team)
            session.flush()
            for member in members:
                member.team_id = team.id
                session.add(member)
            session.commit()
            session.refresh(team)
            return team
        except IntegrityError as exc:
            session.rollback()
            raise AppError(
                code="team_conflict",
                status_code=409,
                message=f"Team '{team.slug}' already exists or references invalid members.",
            ) from exc
        except SQLAlchemyError as exc:
            session.rollback()
            logger.error("Failed to create agent team", exc_info=exc)
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Unable to save agent team in the database.",
            ) from exc
        finally:
            gen.close()

    def update_team(
        self,
        team: AgentTeamRecord,
        members: Sequence[AgentTeamMemberRecord] | None = None,
    ) -> AgentTeamRecord:
        gen = self._open_session()
        session = next(gen)
        try:
            merged = session.merge(team)
            if members is not None:
                session.execute(
                    delete(AgentTeamMemberRecord).where(AgentTeamMemberRecord.team_id == merged.id)
                )
                session.flush()
                for member in members:
                    member.team_id = merged.id
                    session.add(member)
            session.commit()
            session.refresh(merged)
            return merged
        except IntegrityError as exc:
            session.rollback()
            raise AppError(
                code="team_conflict",
                status_code=409,
                message=f"Unable to update team '{team.slug}' due to a constraint conflict.",
            ) from exc
        except SQLAlchemyError as exc:
            session.rollback()
            logger.error("Failed to update agent team", exc_info=exc)
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Unable to update agent team in the database.",
            ) from exc
        finally:
            gen.close()

    def delete_team(self, slug: str) -> bool:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = select(AgentTeamRecord).where(AgentTeamRecord.slug == slug)
            record = session.scalars(stmt).first()
            if record is None:
                return False
            session.delete(record)
            session.commit()
            return True
        except SQLAlchemyError as exc:
            session.rollback()
            logger.error("Failed to delete agent team", exc_info=exc)
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Unable to delete agent team from the database.",
            ) from exc
        finally:
            gen.close()

    def create_run(self, record: AgentTeamRunRecord) -> bool:
        gen = self._open_session()
        session = next(gen)
        try:
            session.add(record)
            session.commit()
            return True
        except SQLAlchemyError as exc:
            session.rollback()
            logger.error("Failed to persist agent team run metadata", exc_info=exc)
            return False
        finally:
            gen.close()

    def list_runs(self, team_id: str, limit: int) -> list[AgentTeamRunRecord]:
        gen = self._open_session()
        session = next(gen)
        try:
            stmt = (
                select(AgentTeamRunRecord)
                .where(AgentTeamRunRecord.team_id == team_id)
                .order_by(AgentTeamRunRecord.created_at.desc())
                .limit(limit)
            )
            return list(session.scalars(stmt).all())
        except SQLAlchemyError as exc:
            logger.error("Failed to list agent team runs", exc_info=exc)
            raise AppError(
                code="database_unavailable",
                status_code=503,
                message="Unable to read agent team runs from the database.",
            ) from exc
        finally:
            gen.close()
