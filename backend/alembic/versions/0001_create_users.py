"""create users table

Revision ID: 0001_users
Revises:
Create Date: 2026-07-03
"""

import sqlalchemy as sa
from alembic import op

revision = "0001_users"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    is_pg = op.get_bind().dialect.name == "postgresql"

    op.create_table(
        "users",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()") if is_pg else None,
            comment="Primary key (UUID, safe to expose publicly).",
        ),
        sa.Column(
            "email",
            sa.String(255),
            nullable=False,
            unique=True,
            comment="Attorney login email. Unique.",
        ),
        sa.Column(
            "hashed_password",
            sa.String(255),
            nullable=False,
            comment="PBKDF2-SHA256 hash of the login password. Never stores plaintext.",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            comment="Row creation timestamp (UTC).",
        ),
        comment="Attorney accounts that can log in to the admin app. Seeded via `make seed`.",
    )


def downgrade() -> None:
    op.drop_table("users")
