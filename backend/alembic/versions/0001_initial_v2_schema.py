"""Initial V2.0 multi-tenant schema and PostgreSQL Row-Level Security policies.

Revision ID: 0001_initial_v2_schema
Revises:
Create Date: 2026-11-28
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

from app.db.base import Base
from app.models import entities  # noqa: F401

revision = "0001_initial_v2_schema"
down_revision = None
branch_labels = None
depends_on = None

TENANT_TABLES = [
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
]


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)

    if bind.dialect.name == "postgresql":
        for table in TENANT_TABLES:
            op.execute(sa.text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
            op.execute(sa.text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY"))
            op.execute(
                sa.text(
                    f"""
                    CREATE POLICY tenant_isolation_{table} ON {table}
                    USING (
                        current_setting('app.system_worker', true) = 'true'
                        OR user_id = NULLIF(current_setting('app.current_user_id', true), '')
                    )
                    WITH CHECK (
                        current_setting('app.system_worker', true) = 'true'
                        OR user_id = NULLIF(current_setting('app.current_user_id', true), '')
                    )
                    """
                )
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in TENANT_TABLES:
            op.execute(sa.text(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table}"))
            op.execute(sa.text(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY"))
    Base.metadata.drop_all(bind=bind)
