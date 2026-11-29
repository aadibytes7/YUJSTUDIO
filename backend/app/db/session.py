"""Database engine, session management, pooling, and PostgreSQL RLS context."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from .base import Base


class DatabaseManager:
    def __init__(self, database_url: str, echo: bool = False) -> None:
        self.database_url = database_url
        self.is_sqlite = database_url.startswith("sqlite")
        connect_args = {}
        kwargs: dict = {"echo": echo, "future": True}

        if self.is_sqlite:
            connect_args["check_same_thread"] = False
            if ":memory:" in database_url:
                kwargs["poolclass"] = StaticPool
        else:
            kwargs["pool_pre_ping"] = True
            kwargs["pool_size"] = 10
            kwargs["max_overflow"] = 20

        self.engine = create_engine(database_url, connect_args=connect_args, **kwargs)
        if self.is_sqlite:
            @event.listens_for(self.engine, "connect")
            def _sqlite_pragma(dbapi_conn, _conn_record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False, expire_on_commit=False)

    def create_all(self) -> None:
        from app.models import entities  # noqa: F401
        Base.metadata.create_all(bind=self.engine)
        self._ensure_additive_columns()

    def _ensure_additive_columns(self) -> None:
        """Safely add nullable additive columns onto pre-existing SQLite/Postgres tables."""
        insp = inspect(self.engine)
        with self.engine.begin() as conn:
            additive_map = {
                "user_sessions": [("workspace_id", "VARCHAR(64)")],
                "brands": [("workspace_id", "VARCHAR(64)"), ("client_label", "VARCHAR(120)")],
                "instagram_accounts": [("workspace_id", "VARCHAR(64)")],
                "oauth_states": [("workspace_id", "VARCHAR(64)")],
                "editorial_plans": [("workspace_id", "VARCHAR(64)")],
                "media_assets": [("workspace_id", "VARCHAR(64)")],
                "campaigns": [("workspace_id", "VARCHAR(64)")],
                "insights_snapshots": [("workspace_id", "VARCHAR(64)")],
                "marketing_strategies": [("workspace_id", "VARCHAR(64)")],
                "creative_briefs": [("workspace_id", "VARCHAR(64)")],
                "audit_logs": [("workspace_id", "VARCHAR(64)")],
                "publish_jobs": [("workspace_id", "VARCHAR(64)")],
                "content": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("creative_brief_json", "JSON" if not self.is_sqlite else "TEXT"),
                    ("intelligence_meta_json", "JSON" if not self.is_sqlite else "TEXT"),
                ],
                "content_versions": [
                    ("creative_brief_json", "JSON" if not self.is_sqlite else "TEXT"),
                    ("intelligence_meta_json", "JSON" if not self.is_sqlite else "TEXT"),
                ],
            }
            for table, cols in additive_map.items():
                if not insp.has_table(table):
                    continue
                existing_cols = {c["name"] for c in insp.get_columns(table)}
                for col, col_type in cols:
                    if col not in existing_cols:
                        conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"))

    @contextmanager
    def session(
        self,
        tenant_user_id: str | None = None,
        *,
        workspace_id: str | None = None,
        system_worker: bool = False,
    ) -> Generator[Session, None, None]:
        db = self.SessionLocal()
        try:
            if not self.is_sqlite:
                if tenant_user_id:
                    db.execute(
                        text("SELECT set_config('app.current_user_id', :uid, true)"),
                        {"uid": tenant_user_id},
                    )
                if workspace_id:
                    db.execute(
                        text("SELECT set_config('app.current_workspace_id', :wid, true)"),
                        {"wid": workspace_id},
                    )
                if system_worker:
                    db.execute(text("SELECT set_config('app.system_worker', 'true', true)"))
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def healthcheck(self) -> bool:
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception:
            return False
