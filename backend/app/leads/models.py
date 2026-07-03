"""SQLAlchemy models for the leads slice: Lead and its append-only audit events."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class LeadState(str, enum.Enum):
    """Lead lifecycle. One-way PENDING -> REACHED_OUT, enforced in service.py."""

    PENDING = "PENDING"
    REACHED_OUT = "REACHED_OUT"


# Shared type. Migrations own the DDL (native enum on PG, string+CHECK on
# SQLite), so never emit CREATE TYPE from the ORM.
LEAD_STATE = SAEnum(LeadState, name="lead_state", create_type=False)


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), index=True)
    resume_path: Mapped[str] = mapped_column(String(500))
    resume_mime: Mapped[str] = mapped_column(String(100))
    state: Mapped[LeadState] = mapped_column(LEAD_STATE, default=LeadState.PENDING)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class LeadStateEvent(Base):
    """One row per state transition — who moved a lead from what to what, when."""

    __tablename__ = "lead_state_events"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    lead_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("leads.id"))
    from_state: Mapped[LeadState] = mapped_column(LEAD_STATE)
    to_state: Mapped[LeadState] = mapped_column(LEAD_STATE)
    # References users.id — the FK is enforced by the DB (migration 0003). Kept
    # as a plain column so this slice doesn't import the auth model. Nullable
    # while auth is a stub; Step 4 records the authenticated actor.
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
