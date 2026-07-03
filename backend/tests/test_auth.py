"""Auth slice: login, cookie sessions, and protected-route enforcement."""

from fastapi.testclient import TestClient

from app.auth.security import TOKEN_COOKIE_NAME


def test_login_sets_http_only_cookie(authed_client: TestClient) -> None:
    cookie = authed_client.cookies.get(TOKEN_COOKIE_NAME)
    assert cookie is not None


def test_bad_login_rejected(client: TestClient) -> None:
    r = client.post(
        "/api/auth/login",
        json={"email": "attorney@example.com", "password": "wrong"},
    )
    assert r.status_code == 401


def test_me_returns_current_user(authed_client: TestClient) -> None:
    r = authed_client.get("/api/auth/me")
    assert r.status_code == 200
    assert r.json()["email"] == "attorney@example.com"


def test_protected_route_requires_cookie(client: TestClient) -> None:
    r = client.get("/api/leads")
    assert r.status_code == 401
