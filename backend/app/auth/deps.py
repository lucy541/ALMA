"""Auth dependencies shared by protected routes."""

from dataclasses import dataclass
from uuid import UUID

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.models import User
from app.auth.security import TOKEN_COOKIE_NAME, decode_access_token
from app.db import get_db


@dataclass
class AuthedUser:
    id: UUID
    email: str


def get_current_user(
    db: Session = Depends(get_db),
    token: str | None = Cookie(default=None, alias=TOKEN_COOKIE_NAME),
) -> AuthedUser:
    if token is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required.")
    try:
        payload = decode_access_token(token)
        user_id = UUID(str(payload["sub"]))
    except (KeyError, TypeError, ValueError) as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid session.") from e

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid session.")
    return AuthedUser(id=user.id, email=user.email)
