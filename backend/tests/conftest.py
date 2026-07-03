"""Shared test fixtures.

Point the app at an isolated temp SQLite DB *before* importing anything from
app (config reads DATABASE_URL at import), migrate it with the real Alembic
migrations, and redirect uploads to a temp dir so tests never touch the repo.
"""

import os
import tempfile
from pathlib import Path

_TMPDIR = Path(tempfile.mkdtemp(prefix="alma-test-"))
os.environ["DATABASE_URL"] = f"sqlite:///{_TMPDIR / 'test.db'}"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.auth.models import User  # noqa: E402
from app.auth.security import hash_password  # noqa: E402
import app.leads.service as service  # noqa: E402
from app.db import BACKEND_DIR, SessionLocal  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _migrate_and_isolate_uploads():
    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")
    service.UPLOADS_DIR = _TMPDIR / "uploads"
    yield


@pytest.fixture
def client() -> TestClient:
    with TestClient(app) as c:
        yield c


@pytest.fixture
def authed_client(client: TestClient) -> TestClient:
    email = "attorney@example.com"
    password = "secret-password"
    with SessionLocal() as db:
        user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
        if user is None:
            db.add(User(email=email, hashed_password=hash_password(password)))
        else:
            user.hashed_password = hash_password(password)
        db.commit()

    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return client
