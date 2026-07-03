"""Idempotently seed the attorney login user."""

from sqlalchemy import select

from app.auth.models import User
from app.auth.security import hash_password
from app.config import settings
from app.db import SessionLocal


def seed() -> None:
    email = settings.seed_attorney_email.lower()
    with SessionLocal() as db:
        user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
        if user is None:
            db.add(
                User(
                    email=email,
                    hashed_password=hash_password(settings.seed_attorney_password),
                )
            )
            db.commit()
            print(f"Created attorney user {email}")
            return
        user.hashed_password = hash_password(settings.seed_attorney_password)
        db.commit()
        print(f"Updated attorney user {email}")


if __name__ == "__main__":
    seed()
