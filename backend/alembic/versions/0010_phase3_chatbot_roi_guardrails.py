"""Add Phase 3 tables: goal_campaign_rules, chatbot_conversations, cost_budget_policies, ab_experiments."""
from __future__ import annotations

from alembic import op

from app.db.base import Base
from app.models import entities  # noqa: F401

revision = "0010_phase3_chatbot_roi_guardrails"
down_revision = "0009_crm_handoff_lifecycle"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    for table in ("ab_experiments", "cost_budget_policies", "chatbot_conversations", "goal_campaign_rules"):
        op.drop_table(table)
