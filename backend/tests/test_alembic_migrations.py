"""Comprehensive Alembic migration tests for PostgreSQL (CI) and SQLite (local/dev)."""
from __future__ import annotations

import os
import subprocess
import sys
import uuid
from contextlib import contextmanager
from pathlib import Path

import pytest
from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine.url import make_url

_BACKEND = Path(__file__).resolve().parents[1]
_ROOT = _BACKEND.parent
_MIGRATE_SCRIPT = _ROOT / "scripts" / "migrate_and_grant.py"

_PG_ADMIN_URL = os.getenv("TEST_POSTGRES_ADMIN_URL", "").strip()
_PG_APP_URL = os.getenv("TEST_POSTGRES_APP_URL", "").strip()


def _make_alembic_cfg(db_url: str) -> AlembicConfig:
    cfg = AlembicConfig(str(_BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(_BACKEND / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def _run_alembic_cli(args: list[str], db_url: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    env.pop("DATABASE_MIGRATION_URL", None)
    env["PYTHONPATH"] = str(_BACKEND)
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=str(_BACKEND),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )


def _run_migrate_script(db_url: str, app_user: str = "", app_password: str = "") -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["DATABASE_MIGRATION_URL"] = db_url
    env["PYTHONPATH"] = str(_BACKEND)
    if app_user:
        env["POSTGRES_APP_USER"] = app_user
    else:
        env.pop("POSTGRES_APP_USER", None)
    if app_password:
        env["POSTGRES_APP_PASSWORD"] = app_password
    else:
        env.pop("POSTGRES_APP_PASSWORD", None)
    return subprocess.run(
        [sys.executable, str(_MIGRATE_SCRIPT)],
        cwd=str(_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )


@contextmanager
def _temp_postgres_db(admin_url: str):
    """Create an isolated temporary PostgreSQL database and drop it afterwards."""
    parsed = make_url(admin_url)
    db_name = f"yuj_mig_test_{uuid.uuid4().hex[:12]}"
    maint_url = parsed.set(database="postgres")
    target_url = parsed.set(database=db_name)

    maint_engine = create_engine(maint_url, isolation_level="AUTOCOMMIT", future=True)
    with maint_engine.connect() as conn:
        conn.execute(text(f'CREATE DATABASE "{db_name}"'))
    try:
        yield target_url.render_as_string(hide_password=False)
    finally:
        with maint_engine.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{db_name}" WITH (FORCE)'))
        maint_engine.dispose()


# ---------------------------------------------------------------------------
# SQLite Compatibility & CLI Tests (Tests F & H)
# ---------------------------------------------------------------------------


def test_sqlite_fresh_migration_capacity_idempotency_and_cli(tmp_path: Path, monkeypatch):
    """Tests D, E, F, H on SQLite: fresh DB, capacity >= 128, idempotency, and CLI checks."""
    db_path = tmp_path / "fresh_sqlite.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.delenv("DATABASE_MIGRATION_URL", raising=False)

    # Fresh migration via script
    res1 = _run_migrate_script(db_url)
    assert res1.returncode == 0

    # Confirm alembic_version.version_num capacity >= 128 on fresh DB
    engine = create_engine(db_url, future=True)
    insp = inspect(engine)
    cols = {c["name"]: c for c in insp.get_columns("alembic_version")}
    assert "version_num" in cols
    assert getattr(cols["version_num"]["type"], "length", 0) >= 128
    assert len("0004_security_rls_worker_reliability") == 36

    # Idempotency: run migration script a second time
    res2 = _run_migrate_script(db_url)
    assert res2.returncode == 0

    # Test F: alembic current, heads, history
    cur = _run_alembic_cli(["current"], db_url)
    assert "0007_publish_uniqueness (head)" in cur.stdout

    heads = _run_alembic_cli(["heads"], db_url)
    assert "0007_publish_uniqueness (head)" in heads.stdout

    hist = _run_alembic_cli(["history"], db_url)
    assert "0004_security_rls_worker_reliability" in hist.stdout
    assert "0007_publish_uniqueness" in hist.stdout
    engine.dispose()


def test_sqlite_existing_varchar32_upgrade_from_0003_through_0004_to_head(tmp_path: Path, monkeypatch):
    """Tests B, C, H on SQLite: simulate pre-existing DB at 0003 with VARCHAR(32), upgrade to head."""
    db_path = tmp_path / "legacy_sqlite.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.delenv("DATABASE_MIGRATION_URL", raising=False)

    # Simulate legacy alembic_version table with VARCHAR(32)
    engine = create_engine(db_url, future=True)
    with engine.begin() as conn:
        conn.execute(
            text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL, CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num))")
        )
    engine.dispose()

    cfg = _make_alembic_cfg(db_url)
    alembic_command.upgrade(cfg, "0003_saas_multi_tenant")

    cur_0003 = _run_alembic_cli(["current"], db_url)
    assert "0003_saas_multi_tenant" in cur_0003.stdout

    # Upgrade through 0004_security_rls_worker_reliability and on to head
    alembic_command.upgrade(cfg, "0004_security_rls_worker_reliability")
    cur_0004 = _run_alembic_cli(["current"], db_url)
    assert "0004_security_rls_worker_reliability" in cur_0004.stdout

    alembic_command.upgrade(cfg, "head")
    cur_head = _run_alembic_cli(["current"], db_url)
    assert "0007_publish_uniqueness (head)" in cur_head.stdout


# ---------------------------------------------------------------------------
# Live PostgreSQL Migration Tests (Tests A, B, C, D, E, F, G)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not _PG_ADMIN_URL,
    reason="Real PostgreSQL admin URL (TEST_POSTGRES_ADMIN_URL) not configured",
)
def test_postgres_fresh_migration_idempotency_cli_and_rls_integrity():
    """Tests A, D, E, F, G on live PostgreSQL: fresh DB -> head, capacity >= 128, idempotency, CLI, RLS & grants."""
    with _temp_postgres_db(_PG_ADMIN_URL) as db_url:
        # Test A: Fresh PostgreSQL migration via migrate_and_grant.py
        app_user = os.getenv("POSTGRES_APP_USER", "yuj_app")
        app_pass = os.getenv("POSTGRES_APP_PASSWORD", "yuj_app_ci_password")
        res1 = _run_migrate_script(db_url, app_user=app_user, app_password=app_pass)
        assert res1.returncode == 0

        # Test D: Verify alembic_version.version_num capacity >= 128
        engine = create_engine(db_url, future=True)
        try:
            insp = inspect(engine)
            cols = {c["name"]: c for c in insp.get_columns("alembic_version")}
            assert "version_num" in cols
            col_len = getattr(cols["version_num"]["type"], "length", None)
            assert col_len is not None and col_len >= 128

            # Test E: Run migrate_and_grant.py a second time (idempotency)
            res2 = _run_migrate_script(db_url, app_user=app_user, app_password=app_pass)
            assert res2.returncode == 0

            # Test F: Verify alembic current, heads, history
            cur = _run_alembic_cli(["current"], db_url)
            assert "0007_publish_uniqueness (head)" in cur.stdout
            heads = _run_alembic_cli(["heads"], db_url)
            assert "0007_publish_uniqueness (head)" in heads.stdout
            hist = _run_alembic_cli(["history"], db_url)
            assert "0004_security_rls_worker_reliability" in hist.stdout

            # Test G: Verify RLS policies, indexes, and grants remain intact
            with engine.connect() as conn:
                rls_tables = {
                    row[0]
                    for row in conn.execute(
                        text(
                            "SELECT relname FROM pg_class c "
                            "JOIN pg_namespace n ON n.oid = c.relnamespace "
                            "WHERE n.nspname = 'public' AND c.relrowsecurity AND c.relforcerowsecurity"
                        )
                    )
                }
                assert {"brands", "content", "publish_jobs", "workspaces", "brand_templates"}.issubset(rls_tables)

                policies = {
                    (row[0], row[1])
                    for row in conn.execute(text("SELECT tablename, policyname FROM pg_policies WHERE schemaname = 'public'"))
                }
                assert ("brands", "workspace_isolation_brands") in policies
                assert ("publish_jobs", "workspace_isolation_publish_jobs") in policies

                indexes = {
                    row[0]
                    for row in conn.execute(
                        text("SELECT indexname FROM pg_indexes WHERE schemaname = 'public' AND tablename = 'publish_jobs'")
                    )
                }
                assert "uq_publish_active_content_version_account" in indexes
                assert "ix_publish_jobs_locked_status" in indexes

                has_grant = conn.execute(
                    text("SELECT has_table_privilege(:u, 'public.brands', 'SELECT, INSERT, UPDATE, DELETE')"),
                    {"u": app_user},
                ).scalar()
                assert has_grant is True
        finally:
            engine.dispose()


@pytest.mark.skipif(
    not _PG_ADMIN_URL,
    reason="Real PostgreSQL admin URL (TEST_POSTGRES_ADMIN_URL) not configured",
)
def test_postgres_existing_varchar32_upgrade_from_0003_through_0004(monkeypatch):
    """Tests B, C, D on live PostgreSQL: pre-existing VARCHAR(32) alembic_version at 0003 -> 0004 -> head."""
    with _temp_postgres_db(_PG_ADMIN_URL) as db_url:
        monkeypatch.setenv("DATABASE_URL", db_url)
        monkeypatch.delenv("DATABASE_MIGRATION_URL", raising=False)

        # Create legacy VARCHAR(32) alembic_version table and stamp/upgrade only 0001..0003
        # Note: we create VARCHAR(32) directly, then temporarily run up to 0003 by simulating
        # a database that already had 0001..0003 applied before this fix.
        engine = create_engine(db_url, future=True)
        try:
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "CREATE TABLE alembic_version ("
                        "version_num VARCHAR(32) NOT NULL, "
                        "CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)"
                        ")"
                    )
                )
            # First run 0001..0003 using Alembic, then explicitly shrink back to VARCHAR(32)
            # to reproduce the exact production state before the fix.
            cfg = _make_alembic_cfg(db_url)
            alembic_command.upgrade(cfg, "0003_saas_multi_tenant")

            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(32)"))

            insp = inspect(engine)
            pre_len = getattr(
                {c["name"]: c for c in insp.get_columns("alembic_version")}["version_num"]["type"],
                "length",
                None,
            )
            assert pre_len == 32

            # Now upgrade through 0004_security_rls_worker_reliability and to head
            alembic_command.upgrade(cfg, "0004_security_rls_worker_reliability")
            cur_0004 = _run_alembic_cli(["current"], db_url)
            assert "0004_security_rls_worker_reliability" in cur_0004.stdout

            alembic_command.upgrade(cfg, "head")
            cur_head = _run_alembic_cli(["current"], db_url)
            assert "0007_publish_uniqueness (head)" in cur_head.stdout

            # Confirm column was widened to >= 128 and 0001..0003 tables/data preserved
            insp_after = inspect(engine)
            post_len = getattr(
                {c["name"]: c for c in insp_after.get_columns("alembic_version")}["version_num"]["type"],
                "length",
                None,
            )
            assert post_len is not None and post_len >= 128
            assert "worker_heartbeats" in insp_after.get_table_names()
        finally:
            engine.dispose()
