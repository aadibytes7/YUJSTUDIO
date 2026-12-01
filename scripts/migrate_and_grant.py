"""Run Alembic migrations as schema owner and ensure restricted app role privileges."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def main() -> int:
    db_url = os.getenv("DATABASE_MIGRATION_URL") or os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("DATABASE_MIGRATION_URL or DATABASE_URL must be set")

    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    app_user = os.getenv("POSTGRES_APP_USER", "yuj_app").strip()
    app_password = os.getenv("POSTGRES_APP_PASSWORD", "").strip()
    if db_url.startswith("postgresql") and app_user:
        engine = create_engine(db_url, future=True)
        with engine.begin() as conn:
            if app_password:
                conn.execute(
                    text(
                        """
                        DO $$
                        BEGIN
                          IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :u) THEN
                            EXECUTE format('CREATE ROLE %I WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT', :u, :p);
                          ELSE
                            EXECUTE format('ALTER ROLE %I WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT', :u, :p);
                          END IF;
                        END
                        $$;
                        """
                    ),
                    {"u": app_user, "p": app_password},
                )
            conn.execute(text(f'GRANT USAGE ON SCHEMA public TO "{app_user}"'))
            conn.execute(text(f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO "{app_user}"'))
            conn.execute(text(f'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO "{app_user}"'))
    print("Migrations and role grants completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
