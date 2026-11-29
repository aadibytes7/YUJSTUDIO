"""AI Marketing Intelligence Engine tables, content brief columns, and PostgreSQL RLS.

Revision ID: 0002_marketing_intelligence
Revises: 0001_initial_v2_schema
Create Date: 2026-11-29
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

from app.db.base import Base
from app.models import entities  # noqa: F401

revision = "0002_marketing_intelligence"
down_revision = "0001_initial_v2_schema"
branch_labels = None
depends_on = None

INTELLIGENCE_TENANT_TABLES = [
    "brand_profiles",
    "marketing_strategies",
    "creative_briefs",
    "content_quality_scores",
]


def upgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)

    # Create any newly introduced tables without failing when 0001 ran against current metadata
    Base.metadata.create_all(bind=bind)

    # Ensure additive JSON columns exist when migrating an older 0001 schema
    json_type = sa.JSON() if bind.dialect.name != "sqlite" else sa.Text()
    for table in ("content", "content_versions"):
        if insp.has_table(table):
            cols = {c["name"] for c in insp.get_columns(table)}
            for col in ("creative_brief_json", "intelligence_meta_json"):
                if col not in cols:
                    op.add_column(table, sa.Column(col, json_type, nullable=True))

    if bind.dialect.name == "postgresql":
        for table in INTELLIGENCE_TENANT_TABLES:
            op.execute(sa.text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
            op.execute(sa.text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY"))
            op.execute(sa.text(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table}"))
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
        for table in INTELLIGENCE_TENANT_TABLES:
            op.execute(sa.text(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table}"))
            op.execute(sa.text(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY"))
    for table in reversed(INTELLIGENCE_TENANT_TABLES):
        op.drop_table(table, if_exists=True)
