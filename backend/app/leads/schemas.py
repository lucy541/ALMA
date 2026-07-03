"""Pydantic schemas at the leads API edge."""

import re
from datetime import datetime
from uuid import UUID

from fastapi import Form, HTTPException
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from app.leads.models import LeadState

# Light email check — avoids pulling in the email-validator dependency, which
# PLAN.md does not list. The frontend mirrors this; the server is authoritative.
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class LeadCreate(BaseModel):
    """Text fields of the public intake form (the resume is a separate upload)."""

    first_name: str
    last_name: str
    email: str

    @field_validator("first_name", "last_name")
    @classmethod
    def _non_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("must not be empty")
        return v

    @field_validator("email")
    @classmethod
    def _valid_email(cls, v: str) -> str:
        v = v.strip()
        if not _EMAIL_RE.match(v):
            raise ValueError("invalid email address")
        return v

    @classmethod
    def as_form(
        cls,
        first_name: str = Form(...),
        last_name: str = Form(...),
        email: str = Form(...),
    ) -> "LeadCreate":
        """Adapt multipart form fields into the model, mapping validation
        errors to 422 (a raw ValidationError in a dependency would 500)."""
        try:
            return cls(first_name=first_name, last_name=last_name, email=email)
        except ValidationError as e:
            raise HTTPException(
                status_code=422,
                detail=[{"loc": list(err["loc"]), "msg": err["msg"]} for err in e.errors()],
            ) from e


class LeadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    first_name: str
    last_name: str
    email: str
    state: LeadState
    resume_mime: str
    created_at: datetime
    updated_at: datetime


class LeadStateUpdate(BaseModel):
    state: LeadState


class LeadPage(BaseModel):
    items: list[LeadOut]
    total: int
    limit: int
    offset: int
