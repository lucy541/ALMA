"""create leads table

Revision ID: 0002_leads
Revises: 0001_users
Create Date: 2026-07-03
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002_leads"
down_revision = "0001_users"
branch_labels = None
depends_on = None

LEAD_STATES = ("PENDING", "REACHED_OUT")


def upgrade() -> None:
    is_pg = op.get_bind().dialect.name == "postgresql"

    if is_pg:
        # citext = case-insensitive email matching at the DB level.
        op.execute("CREATE EXTENSION IF NOT EXISTS citext")
        email_type: sa.types.TypeEngine = postgresql.CITEXT()
        # Native enum type: invalid states unrepresentable.
        state_type: sa.types.TypeEngine = sa.Enum(*LEAD_STATES, name="lead_state")
    else:
        email_type = sa.String(255)
        # No native enums on SQLite — plain string plus a NAMED check constraint
        # (added below) so future batch-mode migrations can target it.
        state_type = sa.String(20)

    extra_constraints = (
        []
        if is_pg
        else [sa.CheckConstraint("state IN ('PENDING', 'REACHED_OUT')", name="ck_leads_state")]
    )

    op.create_table(
        "leads",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()") if is_pg else None,
            comment="Primary key (UUID, safe to expose publicly).",
        ),
        sa.Column("first_name", sa.String(100), nullable=False, comment="Prospect first name."),
        sa.Column("last_name", sa.String(100), nullable=False, comment="Prospect last name."),
        sa.Column(
            "email",
            email_type,
            nullable=False,
            comment="Prospect email (citext on Postgres: case-insensitive). Indexed, not unique — "
            "the same person may submit more than once.",
        ),
        sa.Column(
            "resume_path",
            sa.String(500),
            nullable=False,
            comment="Path of the uploaded resume under backend/uploads/. File is on local disk "
            "for this assignment; production swap is S3 (see DESIGN.md).",
        ),
        sa.Column(
            "resume_mime",
            sa.String(100),
            nullable=False,
            comment="MIME type of the uploaded resume (pdf/doc/docx only).",
        ),
        sa.Column(
            "state",
            state_type,
            nullable=False,
            server_default="PENDING",
            comment="Lead lifecycle state. One-way transition PENDING → REACHED_OUT, enforced in "
            "the service layer; every transition is audited in lead_state_events.",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            comment="Row creation timestamp (UTC).",
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            comment="Last modification timestamp (UTC), maintained by the ORM.",
        ),
        *extra_constraints,
        comment="Prospects who submitted the public intake form. One row per submission.",
    )

    op.create_index("ix_leads_email", "leads", ["email"])


def downgrade() -> None:
    op.drop_index("ix_leads_email", table_name="leads")
    op.drop_table("leads")
    sa.Enum(name="lead_state").drop(op.get_bind(), checkfirst=True)
