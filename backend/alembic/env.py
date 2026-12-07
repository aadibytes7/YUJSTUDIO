"""Alembic environment script."""
from __future__ import annotations

import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import Column, MetaData, PrimaryKeyConstraint, String, Table, engine_from_config, inspect, pool, text
from sqlalchemy.engine import Engine

from app.db.base import Base
from app.models import entities  # noqa: F401

ALEMBIC_VERSION_NUM_LENGTH = 128

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_url() -> str:
    return (
        os.getenv("DATABASE_MIGRATION_URL")
        or os.getenv("DATABASE_URL")
        or config.get_main_option("sqlalchemy.url")
    )


def _ensure_alembic_version_capacity(connectable: Engine, min_length: int = ALEMBIC_VERSION_NUM_LENGTH) -> None:
    """Ensure alembic_version.version_num can store revision IDs longer than 32 chars.

    - Fresh databases: create alembic_version with VARCHAR(128) before Alembic
      creates its default VARCHAR(32) table.
    - Existing PostgreSQL databases: widen version_num to VARCHAR(128) in-place
      without dropping or modifying existing revision rows.
    """
    with connectable.begin() as conn:
        insp = inspect(conn)
        if not insp.has_table("alembic_version"):
            vt = Table(
                "alembic_version",
                MetaData(),
                Column("version_num", String(min_length), nullable=False),
                PrimaryKeyConstraint("version_num", name="alembic_version_pkc"),
            )
            vt.create(bind=conn)
            return

        if conn.dialect.name == "postgresql":
            cols = {c["name"]: c for c in insp.get_columns("alembic_version")}
            ver_col = cols.get("version_num")
            if ver_col is not None:
                col_len = getattr(ver_col["type"], "length", None)
                if col_len is not None and col_len < min_length:
                    conn.execute(
                        text(f"ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR({int(min_length)})")
                    )


def run_migrations_offline() -> None:
    url = get_url()
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    cfg = config.get_section(config.config_ini_section, {})
    cfg["sqlalchemy.url"] = get_url()
    connectable = engine_from_config(cfg, prefix="sqlalchemy.", poolclass=pool.NullPool)
    try:
        _ensure_alembic_version_capacity(connectable)
        with connectable.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
