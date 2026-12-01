"""Master Prompt 02: Multi-platform social accounts, brand templates, CMS categories, receipts & workflow fields.

Revision ID: 0005_social_automation_v2
Revises: 0004_security_rls_worker_reliability
Create Date: 2026-11-29
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0005_social_automation_v2"
down_revision = "0004_security_rls_worker_reliability"
branch_labels = None
depends_on = None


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

    # 1. Brand preferences & guidelines/USP upgrades
    _add_col_if_missing(insp, "brands", "publishing_preferences_json", sa.Column("publishing_preferences_json", sa.JSON(), nullable=True))
    _add_col_if_missing(insp, "brands", "preferred_categories_json", sa.Column("preferred_categories_json", sa.JSON(), nullable=True))

    _add_col_if_missing(insp, "brand_profiles", "unique_selling_propositions_json", sa.Column("unique_selling_propositions_json", sa.JSON(), nullable=True))
    _add_col_if_missing(insp, "brand_profiles", "brand_guidelines", sa.Column("brand_guidelines", sa.Text(), nullable=True))

    # 2. Brand Templates table
    if not insp.has_table("brand_templates"):
        op.create_table(
            "brand_templates",
            sa.Column("id", sa.String(64), primary_key=True),
            sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("workspace_id", sa.String(64), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True),
            sa.Column("brand_id", sa.String(64), sa.ForeignKey("brands.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(120), nullable=False),
            sa.Column("category", sa.String(48), nullable=False, server_default="campaign_creative"),
            sa.Column("content_type", sa.String(32), nullable=False, server_default="image"),
            sa.Column("platform", sa.String(32), nullable=False, server_default="instagram"),
            sa.Column("caption_template", sa.Text(), nullable=False, server_default=""),
            sa.Column("hashtags_json", sa.JSON(), nullable=False),
            sa.Column("visual_direction", sa.Text(), nullable=False, server_default=""),
            sa.Column("dimensions", sa.String(32), nullable=False, server_default="1080x1350"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        _create_index_if_missing(insp, "brand_templates", "ix_brand_templates_brand_id", ["brand_id"])
        _create_index_if_missing(insp, "brand_templates", "ix_brand_templates_workspace_id", ["workspace_id"])

    # 3. Multi-platform social accounts & OAuth states
    _add_col_if_missing(insp, "instagram_accounts", "encrypted_refresh_token", sa.Column("encrypted_refresh_token", sa.Text(), nullable=True))
    _add_col_if_missing(insp, "instagram_accounts", "platform_metadata_json", sa.Column("platform_metadata_json", sa.JSON(), nullable=True))
    _add_col_if_missing(insp, "instagram_accounts", "health_status", sa.Column("health_status", sa.String(32), nullable=True))
    _add_col_if_missing(insp, "instagram_accounts", "last_health_check_at", sa.Column("last_health_check_at", sa.DateTime(timezone=True), nullable=True))

    _add_col_if_missing(insp, "oauth_states", "platform", sa.Column("platform", sa.String(32), nullable=True))
    _add_col_if_missing(insp, "oauth_states", "metadata_json", sa.Column("metadata_json", sa.JSON(), nullable=True))

    # 4. Content & ContentVersion enhancements (categories, templates, intended accounts, reviewer)
    _add_col_if_missing(insp, "content", "category", sa.Column("category", sa.String(48), nullable=True))
    _add_col_if_missing(insp, "content", "template_id", sa.Column("template_id", sa.String(64), nullable=True))
    _add_col_if_missing(insp, "content", "intended_account_ids", sa.Column("intended_account_ids", sa.JSON(), nullable=True))
    _add_col_if_missing(insp, "content", "reviewer_user_id", sa.Column("reviewer_user_id", sa.String(64), nullable=True))

    _add_col_if_missing(insp, "content_versions", "category", sa.Column("category", sa.String(48), nullable=True))
    _add_col_if_missing(insp, "content_versions", "intended_account_ids", sa.Column("intended_account_ids", sa.JSON(), nullable=True))

    # 5. PublishJob multi-platform receipts & reminders
    _add_col_if_missing(insp, "publish_jobs", "platform", sa.Column("platform", sa.String(32), nullable=True))
    _add_col_if_missing(insp, "publish_jobs", "receipt_json", sa.Column("receipt_json", sa.JSON(), nullable=True))
    _add_col_if_missing(insp, "publish_jobs", "reminder_sent_at", sa.Column("reminder_sent_at", sa.DateTime(timezone=True), nullable=True))

    # 6. InsightsSnapshot platform & brand_id denormalization
    _add_col_if_missing(insp, "insights_snapshots", "brand_id", sa.Column("brand_id", sa.String(64), nullable=True))
    _add_col_if_missing(insp, "insights_snapshots", "platform", sa.Column("platform", sa.String(32), nullable=True))

    # Backfill platform on existing jobs/snapshots
    if insp.has_table("publish_jobs") and insp.has_table("instagram_accounts"):
        op.execute(
            sa.text(
                "UPDATE publish_jobs SET platform = COALESCE("
                "(SELECT platform FROM instagram_accounts WHERE instagram_accounts.id = publish_jobs.instagram_account_id), 'instagram'"
                ") WHERE platform IS NULL"
            )
        )
    if insp.has_table("insights_snapshots") and insp.has_table("instagram_accounts"):
        op.execute(
            sa.text(
                "UPDATE insights_snapshots SET "
                "platform = COALESCE((SELECT platform FROM instagram_accounts WHERE instagram_accounts.id = insights_snapshots.instagram_account_id), 'instagram'), "
                "brand_id = COALESCE(brand_id, (SELECT brand_id FROM instagram_accounts WHERE instagram_accounts.id = insights_snapshots.instagram_account_id)) "
                "WHERE platform IS NULL OR brand_id IS NULL"
            )
        )

    # 7. PostgreSQL column widening & RLS policy for brand_templates
    if bind.dialect.name == "postgresql":
        for tbl in ("content", "content_versions"):
            if insp.has_table(tbl):
                op.alter_column(tbl, "content_type", type_=sa.String(32), existing_type=sa.String(24), existing_nullable=False)

        if insp.has_table("brand_templates"):
            op.execute(sa.text("ALTER TABLE brand_templates ENABLE ROW LEVEL SECURITY"))
            op.execute(sa.text("ALTER TABLE brand_templates FORCE ROW LEVEL SECURITY"))
            op.execute(sa.text("DROP POLICY IF EXISTS workspace_isolation_brand_templates ON brand_templates"))
            policy_expr = """
                current_setting('app.system_worker', true) = 'true'
                OR (
                    workspace_id IS NOT NULL
                    AND workspace_id = NULLIF(current_setting('app.current_workspace_id', true), '')
                    AND (
                        COALESCE(current_setting('app.brand_access_mode', true), 'all') <> 'restricted'
                        OR (brand_id IS NOT NULL AND brand_id = ANY(string_to_array(COALESCE(current_setting('app.allowed_brand_ids', true), ''), ',')))
                    )
                )
                OR (
                    workspace_id IS NULL
                    AND user_id = NULLIF(current_setting('app.current_user_id', true), '')
                )
            """
            op.execute(
                sa.text(
                    f"""
                    CREATE POLICY workspace_isolation_brand_templates ON brand_templates
                    USING ({policy_expr})
                    WITH CHECK ({policy_expr})
                    """
                )
            )


def downgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)
    if bind.dialect.name == "postgresql" and insp.has_table("brand_templates"):
        op.execute(sa.text("DROP POLICY IF EXISTS workspace_isolation_brand_templates ON brand_templates"))
    if insp.has_table("brand_templates"):
        op.drop_table("brand_templates")
