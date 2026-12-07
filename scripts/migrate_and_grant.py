"""Run Alembic migrations as schema owner and ensure restricted app role privileges."""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

_PG_IDENT_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")


def _validate_pg_identifier(name: str) -> str:
    if not _PG_IDENT_RE.match(name):
        raise ValueError(f"Invalid PostgreSQL role identifier: {name!r}")
    return name


def main() -> int:
    db_url = (os.getenv("DATABASE_MIGRATION_URL") or os.getenv("DATABASE_URL") or "").strip()
    if not db_url:
        raise RuntimeError("DATABASE_MIGRATION_URL or DATABASE_URL must be set")

    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    try:
        command.upgrade(alembic_cfg, "head")
    except Exception as exc:
        print(f"ERROR: Alembic migration to 'head' failed: {exc}", file=sys.stderr)
        raise

    app_user = os.getenv("POSTGRES_APP_USER", "yuj_app").strip()
    app_password = os.getenv("POSTGRES_APP_PASSWORD", "").strip()
    if db_url.startswith("postgresql") and app_user:
        safe_user = _validate_pg_identifier(app_user)
        engine = create_engine(db_url, future=True, pool_pre_ping=True)
        try:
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
                        {"u": safe_user, "p": app_password},
                    )
                conn.execute(text(f'GRANT USAGE ON SCHEMA public TO "{safe_user}"'))
                conn.execute(
                    text(f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO "{safe_user}"')
                )
                conn.execute(text(f'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO "{safe_user}"'))
        except Exception as exc:
            print(f"ERROR: PostgreSQL role/grant provisioning failed for {safe_user!r}: {exc}", file=sys.stderr)
            raise
        finally:
            engine.dispose()

    print("Migrations and role grants completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
