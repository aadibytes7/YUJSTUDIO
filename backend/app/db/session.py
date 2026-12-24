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
                "brands": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("client_label", "VARCHAR(120)"),
                    ("publishing_preferences_json", "JSON" if not self.is_sqlite else "TEXT"),
                    ("preferred_categories_json", "JSON" if not self.is_sqlite else "TEXT"),
                ],
                "instagram_accounts": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("encrypted_refresh_token", "TEXT"),
                    ("platform_metadata_json", "JSON" if not self.is_sqlite else "TEXT"),
                    ("health_status", "VARCHAR(32)"),
                    ("last_health_check_at", "DATETIME"),
                ],
                "oauth_states": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("platform", "VARCHAR(32)"),
                    ("metadata_json", "JSON" if not self.is_sqlite else "TEXT"),
                ],
                "editorial_plans": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("brand_id", "VARCHAR(64)"),
                    ("strategy_id", "VARCHAR(64)"),
                    ("status", "VARCHAR(32)"),
                    ("approved_by_user_id", "VARCHAR(64)"),
                    ("approved_at", "DATETIME"),
                ],
                "media_assets": [("workspace_id", "VARCHAR(64)")],
                "campaigns": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("attribution_code", "VARCHAR(64)"),
                ],
                "insights_snapshots": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("brand_id", "VARCHAR(64)"),
                    ("platform", "VARCHAR(32)"),
                ],
                "marketing_strategies": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("strategy_spec_json", "JSON" if not self.is_sqlite else "TEXT"),
                    ("approved_by_user_id", "VARCHAR(64)"),
                    ("approved_at", "DATETIME"),
                ],
                "creative_briefs": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("creative_spec_json", "JSON" if not self.is_sqlite else "TEXT"),
                ],
                "brand_profiles": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("unique_selling_propositions_json", "JSON" if not self.is_sqlite else "TEXT"),
                    ("brand_guidelines", "TEXT"),
                    ("positioning", "TEXT"),
                    ("customer_personas_json", "JSON" if not self.is_sqlite else "TEXT"),
                    ("marketing_objectives_json", "JSON" if not self.is_sqlite else "TEXT"),
                    ("geographic_market", "VARCHAR(240)"),
                    ("content_preferences_json", "JSON" if not self.is_sqlite else "TEXT"),
                    ("automation_level", "INTEGER"),
                    ("automation_policy_json", "JSON" if not self.is_sqlite else "TEXT"),
                ],
                "content_quality_scores": [("workspace_id", "VARCHAR(64)")],
                "approvals": [("workspace_id", "VARCHAR(64)")],
                "publish_attempts": [("workspace_id", "VARCHAR(64)")],
                "audit_logs": [("workspace_id", "VARCHAR(64)")],
                "publish_jobs": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("approved_content_version_id", "VARCHAR(64)"),
                    ("platform", "VARCHAR(32)"),
                    ("receipt_json", "JSON" if not self.is_sqlite else "TEXT"),
                    ("reminder_sent_at", "DATETIME"),
                ],
                "content": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("category", "VARCHAR(48)"),
                    ("template_id", "VARCHAR(64)"),
                    ("intended_account_ids", "JSON" if not self.is_sqlite else "TEXT"),
                    ("reviewer_user_id", "VARCHAR(64)"),
                    ("creative_brief_json", "JSON" if not self.is_sqlite else "TEXT"),
                    ("intelligence_meta_json", "JSON" if not self.is_sqlite else "TEXT"),
                ],
                "content_versions": [
                    ("workspace_id", "VARCHAR(64)"),
                    ("category", "VARCHAR(48)"),
                    ("intended_account_ids", "JSON" if not self.is_sqlite else "TEXT"),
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
        brand_access_mode: str = "all",
        allowed_brand_ids: tuple[str, ...] | list[str] = (),
    ) -> Generator[Session, None, None]:
        db = self.SessionLocal()
        try:
            if not self.is_sqlite:
                db.execute(
                    text(
                        "SELECT "
                        "set_config('app.current_user_id', :uid, true), "
                        "set_config('app.current_workspace_id', :wid, true), "
                        "set_config('app.system_worker', :sw, true), "
                        "set_config('app.brand_access_mode', :bam, true), "
                        "set_config('app.allowed_brand_ids', :bids, true)"
                    ),
                    {
                        "uid": tenant_user_id or "",
                        "wid": workspace_id or "",
                        "sw": "true" if system_worker else "false",
                        "bam": brand_access_mode or "all",
                        "bids": ",".join(allowed_brand_ids or ()),
                    },
                )
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def check_rls_role(self) -> dict[str, object]:
        if self.is_sqlite:
            return {"dialect": "sqlite", "rls_enforced": False}
        with self.engine.connect() as conn:
            row = conn.execute(
                text("SELECT current_user, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
            ).first()
            if not row:
                return {"dialect": "postgresql", "rls_enforced": False}
            is_super = bool(row[1])
            bypass = bool(row[2])
            return {
                "dialect": "postgresql",
                "role": str(row[0]),
                "is_superuser": is_super,
                "bypass_rls": bypass,
                "rls_enforced": not is_super and not bypass,
            }

    def healthcheck(self) -> bool:
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception:
            return False
