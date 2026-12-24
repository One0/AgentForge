"""SQLAlchemy 2 engine, session lifecycle, and MySQL readiness helpers."""

from collections.abc import Generator
from typing import Literal

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from agentforge_api.core.config import Settings, get_settings

DatabaseCheckResult = Literal["ok", "error", "not_configured"]

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


class Base(DeclarativeBase):
    """Declarative base shared by all AgentForge domain models."""


def build_mysql_url(settings: Settings) -> URL:
    """Build a safe SQLAlchemy URL without manual string interpolation."""
    return URL.create(
        drivername="mysql+pymysql",
        username=settings.mysql_user,
        password=settings.mysql_password.get_secret_value(),
        host=settings.mysql_host,
        port=settings.mysql_port,
        database=settings.mysql_database,
        query={"charset": "utf8mb4"},
    )


def create_db_engine(settings: Settings) -> Engine:
    """Create a pooled SQLAlchemy engine tuned for MySQL 8.4 LTS."""
    return create_engine(
        build_mysql_url(settings),
        pool_pre_ping=True,
        pool_recycle=1800,
        connect_args={"connect_timeout": settings.mysql_connect_timeout_seconds},
    )


def get_engine(settings: Settings | None = None) -> Engine:
    """Return a lazily initialized process-wide SQLAlchemy engine."""
    global _engine, _session_factory
    if _engine is None:
        resolved = settings or get_settings()
        _engine = create_db_engine(resolved)
        _session_factory = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)
    return _engine


def reset_engine() -> None:
    """Dispose the cached engine and session factory (useful for shutdown and tests)."""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None


def get_db_session() -> Generator[Session]:
    """Yield a database session per request and always close it cleanly."""
    if _session_factory is None:
        get_engine()
    if _session_factory is None:
        raise RuntimeError("Database session factory failed to initialize.")
    session = _session_factory()
    try:
        yield session
    finally:
        session.close()


def check_database_connection(settings: Settings) -> DatabaseCheckResult:
    """Execute a lightweight SELECT 1 probe against MySQL without leaking credentials."""
    if not settings.mysql_password.get_secret_value().strip():
        return "not_configured"
    engine = create_db_engine(settings)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return "ok"
    except SQLAlchemyError:
        return "error"
    finally:
        engine.dispose()
