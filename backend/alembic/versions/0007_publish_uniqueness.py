"""Enforce one active publication per content version and destination."""
from alembic import op
import sqlalchemy as sa

revision = "0007_publish_uniqueness"
down_revision = "0006_ai_intelligence_v3"
branch_labels = None
depends_on = None


def upgrade():
    # Fail safely if old data contains duplicates; never silently delete publication history.
    op.execute(sa.text("""
        CREATE UNIQUE INDEX IF NOT EXISTS uq_publish_active_content_version_account
        ON publish_jobs (content_id, instagram_account_id, COALESCE(approved_content_version, -1))
        WHERE status IN ('SCHEDULED','PROCESSING','PUBLISHING','PUBLISHED','UNCERTAIN')
    """))


def downgrade():
    op.execute(sa.text("DROP INDEX IF EXISTS uq_publish_active_content_version_account"))
