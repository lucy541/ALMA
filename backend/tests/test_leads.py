"""Leads slice: creation + upload validation + the state machine."""

import io
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db import SessionLocal
from app.leads.models import LeadState, LeadStateEvent

_PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def _form(**overrides: str) -> dict[str, str]:
    data = {"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com"}
    data.update(overrides)
    return data


def _pdf(content: bytes = _PDF) -> tuple[str, io.BytesIO, str]:
    return ("cv.pdf", io.BytesIO(content), "application/pdf")


def _create(client: TestClient, **overrides: str):
    return client.post("/api/leads", data=_form(**overrides), files={"resume": _pdf()})


def _audit_count(lead_id: str) -> int:
    with SessionLocal() as s:
        return s.execute(
            select(func.count())
            .select_from(LeadStateEvent)
            .where(LeadStateEvent.lead_id == UUID(lead_id))
        ).scalar_one()


def test_create_ok(client: TestClient) -> None:
    r = _create(client)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["state"] == "PENDING"
    assert body["email"] == "ada@example.com"
    assert UUID(body["id"])


def test_create_triggers_prospect_and_attorney_emails(client: TestClient, monkeypatch) -> None:
    sent: list[tuple[str, str]] = []

    class CapturingEmailService:
        def send(self, to: str, subject: str, html: str) -> None:
            sent.append((to, subject))

    monkeypatch.setattr("app.config.settings.attorney_email", "attorney@example.com")
    monkeypatch.setattr("app.email.service.get_email_service", lambda: CapturingEmailService())

    r = _create(client)
    assert r.status_code == 201, r.text
    assert sent == [
        ("ada@example.com", "We received your immigration case inquiry"),
        ("attorney@example.com", "New lead: Ada Lovelace"),
    ]


def test_create_ignores_client_supplied_state(client: TestClient) -> None:
    # state is server-set; a stray form field must not become the lead's state.
    r = client.post(
        "/api/leads", data=_form(state="REACHED_OUT"), files={"resume": _pdf()}
    )
    assert r.status_code == 201
    assert r.json()["state"] == "PENDING"


def test_bad_file_type_rejected(client: TestClient) -> None:
    r = client.post(
        "/api/leads",
        data=_form(),
        files={"resume": ("cv.txt", io.BytesIO(b"hello"), "text/plain")},
    )
    assert r.status_code == 400


def test_oversize_rejected(client: TestClient) -> None:
    big = io.BytesIO(b"%PDF-" + b"0" * (5 * 1024 * 1024 + 1))
    r = client.post(
        "/api/leads", data=_form(), files={"resume": ("big.pdf", big, "application/pdf")}
    )
    assert r.status_code == 413


def test_valid_transition_writes_audit_row(
    client: TestClient, authed_client: TestClient
) -> None:
    lead_id = _create(client).json()["id"]
    r = authed_client.patch(
        f"/api/leads/{lead_id}", json={"state": LeadState.REACHED_OUT.value}
    )
    assert r.status_code == 200
    assert r.json()["state"] == "REACHED_OUT"
    assert _audit_count(lead_id) == 1


def test_invalid_transition_rejected(client: TestClient, authed_client: TestClient) -> None:
    # PENDING -> PENDING is not a legal move.
    lead_id = _create(client).json()["id"]
    r = authed_client.patch(f"/api/leads/{lead_id}", json={"state": LeadState.PENDING.value})
    assert r.status_code == 422
    assert _audit_count(lead_id) == 0


def test_reverse_transition_rejected(client: TestClient, authed_client: TestClient) -> None:
    lead_id = _create(client).json()["id"]
    assert (
        authed_client.patch(
            f"/api/leads/{lead_id}", json={"state": LeadState.REACHED_OUT.value}
        ).status_code
        == 200
    )
    r = authed_client.patch(f"/api/leads/{lead_id}", json={"state": LeadState.PENDING.value})
    assert r.status_code == 422
    # only the one legal transition was ever audited
    assert _audit_count(lead_id) == 1
