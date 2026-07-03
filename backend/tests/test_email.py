"""Email slice: provider fallback and lead-created background tasks."""

from uuid import uuid4

from fastapi import BackgroundTasks

from app.config import settings
from app.email.console import ConsoleEmailService
from app.email.service import (
    enqueue_lead_created_emails,
    get_email_service,
    send_email_safely,
)
from app.leads.models import Lead, LeadState


def _lead() -> Lead:
    return Lead(
        id=uuid4(),
        first_name="Ada",
        last_name="Lovelace",
        email="ada@example.com",
        resume_path="resume.pdf",
        resume_mime="application/pdf",
        state=LeadState.PENDING,
    )


def test_enqueue_lead_created_emails_adds_prospect_and_attorney_tasks(monkeypatch) -> None:
    monkeypatch.setattr(settings, "attorney_email", "attorney@example.com")
    monkeypatch.setattr(settings, "frontend_url", "http://localhost:3000")

    background_tasks = BackgroundTasks()
    enqueue_lead_created_emails(background_tasks, _lead())

    assert len(background_tasks.tasks) == 2
    recipients = [task.kwargs["to"] for task in background_tasks.tasks]
    assert recipients == ["ada@example.com", "attorney@example.com"]


def test_resend_without_api_key_falls_back_to_console(monkeypatch) -> None:
    monkeypatch.setattr(settings, "email_provider", "resend")
    monkeypatch.setattr(settings, "resend_api_key", None)

    assert isinstance(get_email_service(), ConsoleEmailService)


def test_send_email_safely_swallows_provider_failures(monkeypatch) -> None:
    class BrokenEmailService:
        def send(self, to: str, subject: str, html: str) -> None:
            raise RuntimeError("provider down")

    monkeypatch.setattr("app.email.service.get_email_service", lambda: BrokenEmailService())

    send_email_safely("ada@example.com", "Subject", "<p>Body</p>")
