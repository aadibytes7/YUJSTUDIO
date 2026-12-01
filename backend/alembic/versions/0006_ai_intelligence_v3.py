"""Master Prompt 03: AI Marketing Intelligence V3 tables, brand automation policy, competitor benchmarks, recommendations & assistant logs.

Revision ID: 0006_ai_intelligence_v3
Revises: 0005_social_automation_v2
Create Date: 2026-11-30
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0006_ai_intelligence_v3"
down_revision = "0005_social_automation_v2"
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

    # 1. Brand Profile V3 intelligence & automation policy fields
    _add_col_if_missing(insp, "brand_profiles", "positioning", sa.Column("positioning", sa.Text(), nullable=True))
    _add_col_if_missing(insp, "brand_profiles", "customer_personas_json", sa.Column("customer_personas_json", sa.JSON(), nullable=True))
    _add_col_if_missing(insp, "brand_profiles", "marketing_objectives_json", sa.Column("marketing_objectives_json", sa.JSON(), nullable=True))
    _add_col_if_missing(insp, "brand_profiles", "geographic_market", sa.Column("geographic_market", sa.String(240), nullable=True))
    _add_col_if_missing(insp, "brand_profiles", "content_preferences_json", sa.Column("content_preferences_json", sa.JSON(), nullable=True))
    _add_col_if_missing(insp, "brand_profiles", "automation_level", sa.Column("automation_level", sa.Integer(), nullable=True))
    _add_col_if_missing(insp, "brand_profiles", "automation_policy_json", sa.Column("automation_policy_json", sa.JSON(), nullable=True))

    # 2. Marketing Strategy, Editorial Plan & Creative Brief extensions
    _add_col_if_missing(insp, "marketing_strategies", "strategy_spec_json", sa.Column("strategy_spec_json", sa.JSON(), nullable=True))
    _add_col_if_missing(insp, "marketing_strategies", "approved_by_user_id", sa.Column("approved_by_user_id", sa.String(64), nullable=True))
    _add_col_if_missing(insp, "marketing_strategies", "approved_at", sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True))

    _add_col_if_missing(insp, "editorial_plans", "brand_id", sa.Column("brand_id", sa.String(64), nullable=True))
    _add_col_if_missing(insp, "editorial_plans", "strategy_id", sa.Column("strategy_id", sa.String(64), nullable=True))
    _add_col_if_missing(insp, "editorial_plans", "status", sa.Column("status", sa.String(32), nullable=True))
    _add_col_if_missing(insp, "editorial_plans", "approved_by_user_id", sa.Column("approved_by_user_id", sa.String(64), nullable=True))
    _add_col_if_missing(insp, "editorial_plans", "approved_at", sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True))

    _add_col_if_missing(insp, "creative_briefs", "creative_spec_json", sa.Column("creative_spec_json", sa.JSON(), nullable=True))

    # 3. Competitor Benchmarks
    if not insp.has_table("competitor_benchmarks"):
        op.create_table(
            "competitor_benchmarks",
            sa.Column("id", sa.String(64), primary_key=True),
            sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("workspace_id", sa.String(64), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True),
            sa.Column("brand_id", sa.String(64), sa.ForeignKey("brands.id", ondelete="CASCADE"), nullable=False),
            sa.Column("competitor_name", sa.String(160), nullable=False),
            sa.Column("platform", sa.String(32), nullable=False, server_default="instagram"),
            sa.Column("handle", sa.String(120), nullable=False, server_default=""),
            sa.Column("source_type", sa.String(32), nullable=False, server_default="operator_observed"),
            sa.Column("follower_count", sa.Integer(), nullable=True),
            sa.Column("posting_frequency_per_week", sa.Float(), nullable=True),
            sa.Column("avg_engagement_rate", sa.Float(), nullable=True),
            sa.Column("content_themes_json", sa.JSON(), nullable=False),
            sa.Column("top_formats_json", sa.JSON(), nullable=False),
            sa.Column("trending_hashtags_json", sa.JSON(), nullable=False),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        _create_index_if_missing(insp, "competitor_benchmarks", "ix_competitor_benchmarks_brand", ["brand_id"])
        _create_index_if_missing(insp, "competitor_benchmarks", "ix_competitor_benchmarks_wks", ["workspace_id"])

    # 4. Self-Improving Strategy Recommendations
    if not insp.has_table("strategy_recommendations"):
        op.create_table(
            "strategy_recommendations",
            sa.Column("id", sa.String(64), primary_key=True),
            sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("workspace_id", sa.String(64), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True),
            sa.Column("brand_id", sa.String(64), sa.ForeignKey("brands.id", ondelete="CASCADE"), nullable=False),
            sa.Column("strategy_id", sa.String(64), sa.ForeignKey("marketing_strategies.id", ondelete="SET NULL"), nullable=True),
            sa.Column("category", sa.String(48), nullable=False),
            sa.Column("title", sa.String(200), nullable=False),
            sa.Column("recommendation", sa.Text(), nullable=False),
            sa.Column("evidence_json", sa.JSON(), nullable=False),
            sa.Column("confidence_level", sa.String(24), nullable=False, server_default="low"),
            sa.Column("status", sa.String(24), nullable=False, server_default="pending"),
            sa.Column("acted_by_user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("acted_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        _create_index_if_missing(insp, "strategy_recommendations", "ix_strategy_recs_brand", ["brand_id"])
        _create_index_if_missing(insp, "strategy_recommendations", "ix_strategy_recs_wks", ["workspace_id"])

    # 5. AI Assistant Interactions (Usage, Cost & Audit)
    if not insp.has_table("assistant_interactions"):
        op.create_table(
            "assistant_interactions",
            sa.Column("id", sa.String(64), primary_key=True),
            sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("workspace_id", sa.String(64), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True),
            sa.Column("brand_id", sa.String(64), sa.ForeignKey("brands.id", ondelete="SET NULL"), nullable=True),
            sa.Column("prompt", sa.Text(), nullable=False),
            sa.Column("detected_intent", sa.String(64), nullable=False),
            sa.Column("action_taken", sa.String(64), nullable=False, server_default="advisory_only"),
            sa.Column("response_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("payload_json", sa.JSON(), nullable=False),
            sa.Column("generation_source", sa.String(48), nullable=False, server_default="brand_intelligence_engine"),
            sa.Column("estimated_tokens", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        _create_index_if_missing(insp, "assistant_interactions", "ix_assistant_interactions_brand", ["brand_id"])
        _create_index_if_missing(insp, "assistant_interactions", "ix_assistant_interactions_wks", ["workspace_id"])

    # 6. PostgreSQL RLS Policies for new tenant tables
    if bind.dialect.name == "postgresql":
        for tbl in ("competitor_benchmarks", "strategy_recommendations", "assistant_interactions"):
            if not insp.has_table(tbl):
                continue
            op.execute(sa.text(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY"))
            op.execute(sa.text(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY"))
            op.execute(sa.text(f"DROP POLICY IF EXISTS workspace_isolation_{tbl} ON {tbl}"))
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
                    CREATE POLICY workspace_isolation_{tbl} ON {tbl}
                    USING ({policy_expr})
                    WITH CHECK ({policy_expr})
                    """
                )
            )


def downgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)
    for tbl in ("assistant_interactions", "strategy_recommendations", "competitor_benchmarks"):
        if bind.dialect.name == "postgresql" and insp.has_table(tbl):
            op.execute(sa.text(f"DROP POLICY IF EXISTS workspace_isolation_{tbl} ON {tbl}"))
        if insp.has_table(tbl):
            op.drop_table(tbl)
