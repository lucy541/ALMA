"""create lead_state_events audit table

Revision ID: 0003_lead_state_events
Revises: 0002_leads
Create Date: 2026-07-03
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003_lead_state_events"
down_revision = "0002_leads"
branch_labels = None
depends_on = None

LEAD_STATES = ("PENDING", "REACHED_OUT")


def _state_type(is_pg: bool) -> sa.types.TypeEngine:
    """Reuse the lead_state enum created in 0002 — do not re-create the type.

    On SQLite: plain strings; each column gets its OWN named check constraint
    below (two sa.Enum columns would emit two constraints with the same name,
    which alembic batch mode silently mishandles).
    """
    if is_pg:
        return postgresql.ENUM(*LEAD_STATES, name="lead_state", create_type=False)
    return sa.String(20)


def upgrade() -> None:
    is_pg = op.get_bind().dialect.name == "postgresql"

    states = "'PENDING', 'REACHED_OUT'"
    extra_constraints = (
        []
        if is_pg
        else [
            sa.CheckConstraint(
                f"from_state IN ({states})", name="ck_lead_state_events_from_state"
            ),
            sa.CheckConstraint(f"to_state IN ({states})", name="ck_lead_state_events_to_state"),
        ]
    )

    op.create_table(
        "lead_state_events",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()") if is_pg else None,
            comment="Primary key (UUID).",
        ),
        sa.Column(
            "lead_id",
            sa.Uuid(),
            sa.ForeignKey("leads.id", name="fk_lead_state_events_lead_id"),
            nullable=False,
            comment="Lead this event belongs to. No cascade: audit rows outlive nothing — "
            "the app has no lead deletion path, and audit history must never vanish silently.",
        ),
        sa.Column(
            "from_state",
            _state_type(is_pg),
            nullable=False,
            comment="State before the transition.",
        ),
        sa.Column(
            "to_state",
            _state_type(is_pg),
            nullable=False,
            comment="State after the transition.",
        ),
        sa.Column(
            "actor_user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", name="fk_lead_state_events_actor_user_id"),
            nullable=True,
            comment="Attorney who performed the transition. Nullable only for system-initiated "
            "changes; normal transitions always record the authenticated user.",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            comment="When the transition happened (UTC).",
        ),
        *extra_constraints,
        comment="Append-only audit log of lead state transitions (who did what, when). "
        "Rows are never updated or deleted.",
    )

    op.create_index("ix_lead_state_events_lead_id", "lead_state_events", ["lead_id"])


def downgrade() -> None:
    op.drop_index("ix_lead_state_events_lead_id", table_name="lead_state_events")
    op.drop_table("lead_state_events")
