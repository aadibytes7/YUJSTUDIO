"""Add Phase 1 ecosystem tables (offers, personas, event_logs, event_subscriptions, field_lead_captures) and campaign attribution_code."""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

from app.db.base import Base
from app.models import entities  # noqa: F401

revision = "0008_event_bus_offers_personas"
down_revision = "0007_publish_uniqueness"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)
    Base.metadata.create_all(bind=bind)
    if insp.has_table("campaigns"):
        cols = {c["name"] for c in insp.get_columns("campaigns")}
        if "attribution_code" not in cols:
            op.add_column("campaigns", sa.Column("attribution_code", sa.String(64), nullable=True))


def downgrade() -> None:
    for table in ("field_lead_captures", "event_subscriptions", "event_logs", "personas", "offers"):
        op.drop_table(table)
    op.drop_column("campaigns", "attribution_code")
