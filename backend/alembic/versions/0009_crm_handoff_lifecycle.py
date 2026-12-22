"""Add Phase 2 tables: crm_records, field_tasks, sales_pro_handoffs, lifecycle_entities, d2c_orders."""
from __future__ import annotations

from alembic import op

from app.db.base import Base
from app.models import entities  # noqa: F401

revision = "0009_crm_handoff_lifecycle"
down_revision = "0008_event_bus_offers_personas"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    for table in ("d2c_orders", "lifecycle_entities", "sales_pro_handoffs", "field_tasks", "crm_records"):
        op.drop_table(table)
