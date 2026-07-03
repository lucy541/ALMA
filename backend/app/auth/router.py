"""HTTP routes for attorney authentication."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import AuthedUser, get_current_user
from app.auth.models import User
from app.auth.schemas import CurrentUserOut, LoginIn, LoginOut
from app.auth.security import TOKEN_COOKIE_NAME, create_access_token, verify_password
from app.config import settings
from app.db import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=LoginOut)
def login_endpoint(body: LoginIn, response: Response, db: Session = Depends(get_db)) -> LoginOut:
    user = db.execute(select(User).where(User.email == body.email)).scalar_one_or_none()
    if user is None or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password.")

    token = create_access_token(user.id, user.email)
    # Cookie lifetime mirrors token expiry so the browser never holds a dead
    # cookie (or drops a live one early); secure is an env switch for HTTPS.
    response.set_cookie(
        TOKEN_COOKIE_NAME,
        token,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=settings.jwt_expires_minutes * 60,
        path="/",
    )
    return LoginOut(user_id=user.id, email=user.email)


@router.post("/logout", status_code=204)
def logout_endpoint(response: Response) -> None:
    response.delete_cookie(TOKEN_COOKIE_NAME, path="/")


@router.get("/me", response_model=CurrentUserOut)
def me_endpoint(user: AuthedUser = Depends(get_current_user)) -> CurrentUserOut:
    return CurrentUserOut(id=user.id, email=user.email)
