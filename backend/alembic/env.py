"""Alembic environment — pulls the database URL from app.db (one source of
truth, including the SQLite zero-credential fallback).

Migrations are hand-written, one table per revision, so there is no
autogenerate metadata here.
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.db import get_database_url

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Escape % so configparser interpolation never mangles passwords in the URL.
config.set_main_option("sqlalchemy.url", get_database_url().replace("%", "%%"))

target_metadata = None


def run_migrations_offline() -> None:
    """Emit migration SQL to stdout without a live connection."""
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against the configured database."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
