"""Alembic migration environment configured from AgentForge runtime Settings."""

from logging.config import fileConfig

from alembic import context

from agentforge_api.core.config import get_settings
from agentforge_api.core.database import Base, build_mysql_url, create_db_engine
from agentforge_api.modules.agents import models as agent_models  # noqa: F401
from agentforge_api.modules.audit import models as audit_models  # noqa: F401
from agentforge_api.modules.auth import models as auth_models  # noqa: F401
from agentforge_api.modules.providers import models as provider_models  # noqa: F401
from agentforge_api.modules.teams import models as team_models  # noqa: F401
from agentforge_api.modules.workflows import models as workflow_models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in offline mode without embedding credentials in SQL output."""
    settings = get_settings()
    masked_url = build_mysql_url(settings).render_as_string(hide_password=True)
    context.configure(
        url=masked_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in online mode using the configured MySQL engine."""
    settings = get_settings()
    engine = create_db_engine(settings)
    try:
        with engine.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
