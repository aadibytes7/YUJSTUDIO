"""SaaS multi-tenant workspaces, 5 roles, billing, agency links, notifications, and usage tracking.

Revision ID: 0003_saas_multi_tenant
Revises: 0002_marketing_intelligence
Create Date: 2026-11-29
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

from app.db.base import Base
from app.models import entities  # noqa: F401

revision = "0003_saas_multi_tenant"
down_revision = "0002_marketing_intelligence"
branch_labels = None
depends_on = None

WORKSPACE_SCOPED_TABLES = [
    "workspace_members",
    "workspace_invitations",
    "brand_permissions",
    "client_review_links",
    "notifications",
    "notification_preferences",
    "usage_records",
]


def upgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)
    Base.metadata.create_all(bind=bind)

    for table in (
        "user_sessions",
        "brands",
        "instagram_accounts",
        "oauth_states",
        "editorial_plans",
        "media_assets",
        "campaigns",
        "content",
        "publish_jobs",
        "insights_snapshots",
        "marketing_strategies",
        "creative_briefs",
        "audit_logs",
    ):
        if insp.has_table(table):
            cols = {c["name"] for c in insp.get_columns(table)}
            if "workspace_id" not in cols:
                op.add_column(table, sa.Column("workspace_id", sa.String(64), nullable=True))
            if table == "brands" and "client_label" not in cols:
                op.add_column(table, sa.Column("client_label", sa.String(120), nullable=True))

    if bind.dialect.name == "postgresql":
        for table in WORKSPACE_SCOPED_TABLES:
            cols = {c["name"] for c in insp.get_columns(table)} if insp.has_table(table) else set()
            has_user_id = "user_id" in cols
            user_clause = (
                "OR (user_id IS NOT NULL AND user_id = NULLIF(current_setting('app.current_user_id', true), ''))"
                if has_user_id
                else ""
            )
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
                        {user_clause}
                    )
                    WITH CHECK (
                        current_setting('app.system_worker', true) = 'true'
                        OR workspace_id = NULLIF(current_setting('app.current_workspace_id', true), '')
                        {user_clause}
                    )
                    """
                )
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in WORKSPACE_SCOPED_TABLES:
            op.execute(sa.text(f"DROP POLICY IF EXISTS workspace_isolation_{table} ON {table}"))
            op.execute(sa.text(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY"))
    for table in reversed(WORKSPACE_SCOPED_TABLES + ["billing_events", "workspaces"]):
        op.drop_table(table, if_exists=True)
