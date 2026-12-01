"""Workspace-scoped PostgreSQL RLS, child workspace_id columns, worker heartbeats, and reliability indexes.

Revision ID: 0004_security_rls_worker_reliability
Revises: 0003_saas_multi_tenant
Create Date: 2026-11-29
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0004_security_rls_worker_reliability"
down_revision = "0003_saas_multi_tenant"
branch_labels = None
depends_on = None

CORE_TENANT_TABLES = [
    "brands",
    "instagram_accounts",
    "oauth_states",
    "editorial_plans",
    "media_assets",
    "campaigns",
    "content",
    "content_versions",
    "approvals",
    "publish_jobs",
    "publish_attempts",
    "insights_snapshots",
    "brand_profiles",
    "marketing_strategies",
    "creative_briefs",
    "content_quality_scores",
]

BRAND_FILTERED_TABLES = {
    "brands": "id",
    "instagram_accounts": "brand_id",
    "media_assets": "brand_id",
    "campaigns": "brand_id",
    "content": "brand_id",
    "publish_jobs": "brand_id",
    "brand_profiles": "brand_id",
    "marketing_strategies": "brand_id",
    "creative_briefs": "brand_id",
    "content_quality_scores": "brand_id",
}

WORKSPACE_ONLY_TABLES = [
    "workspace_invitations",
    "client_review_links",
]

WORKSPACE_OR_USER_TABLES = [
    "brand_permissions",
    "notifications",
    "notification_preferences",
    "usage_records",
    "audit_logs",
]


def _add_col_if_missing(insp, table: str, col_name: str, col_def: sa.Column) -> None:
    if not insp.has_table(table):
        return
    cols = {c["name"] for c in insp.get_columns(table)}
    if col_name not in cols:
        op.add_column(table, col_def)


def _create_index_if_missing(insp, table: str, idx_name: str, columns: list[str]) -> None:
    if not insp.has_table(table):
        return
    existing = {i["name"] for i in insp.get_indexes(table)}
    if idx_name not in existing:
        op.create_index(idx_name, table, columns)


def upgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)

    # 1. Add workspace_id to child tables that previously lacked it
    for table in ("content_versions", "approvals", "publish_attempts", "brand_profiles", "content_quality_scores"):
        _add_col_if_missing(insp, table, "workspace_id", sa.Column("workspace_id", sa.String(64), nullable=True))
        _create_index_if_missing(insp, table, f"ix_{table}_workspace_id", ["workspace_id"])

    # 2. Add approved_content_version_id and reliability indexes to publish_jobs
    _add_col_if_missing(
        insp,
        "publish_jobs",
        "approved_content_version_id",
        sa.Column("approved_content_version_id", sa.String(64), nullable=True),
    )
    _create_index_if_missing(insp, "publish_jobs", "ix_publish_jobs_locked_status", ["status", "locked_at"])
    _create_index_if_missing(insp, "publish_jobs", "ix_publish_jobs_content_account", ["content_id", "instagram_account_id"])
    _create_index_if_missing(insp, "publish_jobs", "ix_publish_jobs_wks_idempotency", ["workspace_id", "idempotency_key"])

    # 3. Create worker_heartbeats table if missing
    if not insp.has_table("worker_heartbeats"):
        op.create_table(
            "worker_heartbeats",
            sa.Column("worker_id", sa.String(120), primary_key=True),
            sa.Column("hostname", sa.String(120), nullable=False, server_default=""),
            sa.Column("pid", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("status", sa.String(32), nullable=False, server_default="running"),
            sa.Column("jobs_processed", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("last_heartbeat_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("metadata_json", sa.JSON(), nullable=False),
        )
        op.create_index("ix_worker_heartbeats_last_hb", "worker_heartbeats", ["last_heartbeat_at"])

    # 4. Backfill workspace_id from parent records
    if insp.has_table("content") and insp.has_table("content_versions"):
        op.execute(
            sa.text(
                "UPDATE content_versions SET workspace_id = (SELECT workspace_id FROM content WHERE content.id = content_versions.content_id) "
                "WHERE workspace_id IS NULL"
            )
        )
    if insp.has_table("content") and insp.has_table("approvals"):
        op.execute(
            sa.text(
                "UPDATE approvals SET workspace_id = (SELECT workspace_id FROM content WHERE content.id = approvals.content_id) "
                "WHERE workspace_id IS NULL"
            )
        )
    if insp.has_table("publish_jobs") and insp.has_table("publish_attempts"):
        op.execute(
            sa.text(
                "UPDATE publish_attempts SET workspace_id = (SELECT workspace_id FROM publish_jobs WHERE publish_jobs.id = publish_attempts.publish_job_id) "
                "WHERE workspace_id IS NULL"
            )
        )
    if insp.has_table("brands") and insp.has_table("brand_profiles"):
        op.execute(
            sa.text(
                "UPDATE brand_profiles SET workspace_id = (SELECT workspace_id FROM brands WHERE brands.id = brand_profiles.brand_id) "
                "WHERE workspace_id IS NULL"
            )
        )
    if insp.has_table("content") and insp.has_table("content_quality_scores"):
        op.execute(
            sa.text(
                "UPDATE content_quality_scores SET workspace_id = (SELECT workspace_id FROM content WHERE content.id = content_quality_scores.content_id) "
                "WHERE workspace_id IS NULL AND content_id IS NOT NULL"
            )
        )

    # 5. PostgreSQL FKs + strict workspace-and-brand-scoped Row-Level Security
    if bind.dialect.name == "postgresql":
        for table in ("content_versions", "approvals", "publish_attempts", "brand_profiles", "content_quality_scores"):
            fk_name = f"fk_{table}_workspace_id"
            existing_fks = {fk["name"] for fk in insp.get_foreign_keys(table)}
            if fk_name not in existing_fks:
                op.create_foreign_key(fk_name, table, "workspaces", ["workspace_id"], ["id"], ondelete="CASCADE")

        # Strict workspace-isolated policies for all core tenant tables
        for table in CORE_TENANT_TABLES:
            op.execute(sa.text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
            op.execute(sa.text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY"))
            op.execute(sa.text(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table}"))
            op.execute(sa.text(f"DROP POLICY IF EXISTS workspace_isolation_{table} ON {table}"))

            brand_col = BRAND_FILTERED_TABLES.get(table)
            if brand_col:
                brand_guard = (
                    f"AND ("
                    f"COALESCE(current_setting('app.brand_access_mode', true), 'all') <> 'restricted' "
                    f"OR ({brand_col} IS NOT NULL AND {brand_col} = ANY(string_to_array(COALESCE(current_setting('app.allowed_brand_ids', true), ''), ',')))"
                    f")"
                )
            else:
                brand_guard = ""

            policy_expr = f"""
                current_setting('app.system_worker', true) = 'true'
                OR (
                    workspace_id IS NOT NULL
                    AND workspace_id = NULLIF(current_setting('app.current_workspace_id', true), '')
                    {brand_guard}
                )
                OR (
                    workspace_id IS NULL
                    AND user_id = NULLIF(current_setting('app.current_user_id', true), '')
                )
            """
            op.execute(
                sa.text(
                    f"""
                    CREATE POLICY workspace_isolation_{table} ON {table}
                    USING ({policy_expr})
                    WITH CHECK ({policy_expr})
                    """
                )
            )

        # Workspace-only tables (no user_id column)
        for table in WORKSPACE_ONLY_TABLES:
            op.execute(sa.text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
            op.execute(sa.text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY"))
            op.execute(sa.text(f"DROP POLICY IF EXISTS workspace_isolation_{table} ON {table}"))
            op.execute(
                sa.text(
                    f"""
                    CREATE POLICY workspace_isolation_{table} ON {table}
                    USING (
                        current_setting('app.system_worker', true) = 'true'
                        OR workspace_id = NULLIF(current_setting('app.current_workspace_id', true), '')
                    )
                    WITH CHECK (
                        current_setting('app.system_worker', true) = 'true'
                        OR workspace_id = NULLIF(current_setting('app.current_workspace_id', true), '')
                    )
                    """
                )
            )

        # Workspace-or-personal tables
        for table in WORKSPACE_OR_USER_TABLES:
            op.execute(sa.text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
            op.execute(sa.text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY"))
            op.execute(sa.text(f"DROP POLICY IF EXISTS workspace_isolation_{table} ON {table}"))
            op.execute(
                sa.text(
                    f"""
                    CREATE POLICY workspace_isolation_{table} ON {table}
                    USING (
                        current_setting('app.system_worker', true) = 'true'
                        OR (
                            workspace_id IS NOT NULL
                            AND workspace_id = NULLIF(current_setting('app.current_workspace_id', true), '')
                        )
                        OR (
                            workspace_id IS NULL
                            AND user_id IS NOT NULL
                            AND user_id = NULLIF(current_setting('app.current_user_id', true), '')
                        )
                    )
                    WITH CHECK (
                        current_setting('app.system_worker', true) = 'true'
                        OR (
                            workspace_id IS NOT NULL
                            AND workspace_id = NULLIF(current_setting('app.current_workspace_id', true), '')
                        )
                        OR (
                            user_id IS NOT NULL
                            AND user_id = NULLIF(current_setting('app.current_user_id', true), '')
                        )
                    )
                    """
                )
            )

        # workspace_members & workspaces (non-recursive RLS)
        op.execute(sa.text("ALTER TABLE workspace_members ENABLE ROW LEVEL SECURITY"))
        op.execute(sa.text("ALTER TABLE workspace_members FORCE ROW LEVEL SECURITY"))
        op.execute(sa.text("DROP POLICY IF EXISTS workspace_isolation_workspace_members ON workspace_members"))
        op.execute(
            sa.text(
                """
                CREATE POLICY workspace_isolation_workspace_members ON workspace_members
                USING (
                    current_setting('app.system_worker', true) = 'true'
                    OR workspace_id = NULLIF(current_setting('app.current_workspace_id', true), '')
                    OR user_id = NULLIF(current_setting('app.current_user_id', true), '')
                )
                WITH CHECK (
                    current_setting('app.system_worker', true) = 'true'
                    OR workspace_id = NULLIF(current_setting('app.current_workspace_id', true), '')
                    OR user_id = NULLIF(current_setting('app.current_user_id', true), '')
                )
                """
            )
        )

        op.execute(sa.text("ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY"))
        op.execute(sa.text("ALTER TABLE workspaces FORCE ROW LEVEL SECURITY"))
        op.execute(sa.text("DROP POLICY IF EXISTS workspace_isolation_workspaces ON workspaces"))
        op.execute(
            sa.text(
                """
                CREATE POLICY workspace_isolation_workspaces ON workspaces
                USING (
                    current_setting('app.system_worker', true) = 'true'
                    OR owner_user_id = NULLIF(current_setting('app.current_user_id', true), '')
                    OR id = NULLIF(current_setting('app.current_workspace_id', true), '')
                    OR EXISTS (
                        SELECT 1 FROM workspace_members wm
                        WHERE wm.workspace_id = workspaces.id
                          AND wm.user_id = NULLIF(current_setting('app.current_user_id', true), '')
                          AND wm.status = 'active'
                    )
                )
                WITH CHECK (
                    current_setting('app.system_worker', true) = 'true'
                    OR owner_user_id = NULLIF(current_setting('app.current_user_id', true), '')
                    OR id = NULLIF(current_setting('app.current_workspace_id', true), '')
                )
                """
            )
        )


def downgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)
    if bind.dialect.name == "postgresql":
        for table in ("workspaces", "workspace_members") + tuple(WORKSPACE_OR_USER_TABLES) + tuple(WORKSPACE_ONLY_TABLES) + tuple(CORE_TENANT_TABLES):
            if insp.has_table(table):
                op.execute(sa.text(f"DROP POLICY IF EXISTS workspace_isolation_{table} ON {table}"))
                op.execute(sa.text(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY"))
    if insp.has_table("worker_heartbeats"):
        op.drop_table("worker_heartbeats")
