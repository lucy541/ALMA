"""Pydantic schemas for auth API edges."""

import re
from uuid import UUID

from pydantic import BaseModel, field_validator

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class LoginIn(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def _valid_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not _EMAIL_RE.match(v):
            raise ValueError("invalid email address")
        return v


class LoginOut(BaseModel):
    user_id: UUID
    email: str


class CurrentUserOut(BaseModel):
    id: UUID
    email: str
