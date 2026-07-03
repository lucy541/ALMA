"""Email service interface and background-task helpers."""

import logging
from typing import Protocol

from fastapi import BackgroundTasks

from app.config import settings
from app.email.templates import attorney_alert, prospect_confirmation
from app.leads.models import Lead

logger = logging.getLogger(__name__)


class EmailService(Protocol):
    def send(self, to: str, subject: str, html: str) -> None:
        """Send one HTML email."""


def get_email_service() -> EmailService:
    if settings.email_provider == "resend":
        if settings.resend_api_key:
            from app.email.resend import ResendEmailService

            return ResendEmailService(
                api_key=settings.resend_api_key,
                from_email=settings.resend_from_email,
            )
        logger.warning("EMAIL_PROVIDER=resend but RESEND_API_KEY is unset; using console email.")

    from app.email.console import ConsoleEmailService

    return ConsoleEmailService()


def send_email_safely(to: str, subject: str, html: str) -> None:
    try:
        get_email_service().send(to=to, subject=subject, html=html)
    except Exception:
        logger.exception("Email send failed; lead creation remains committed.")


def enqueue_lead_created_emails(background_tasks: BackgroundTasks, lead: Lead) -> None:
    prospect = prospect_confirmation(lead)
    attorney = attorney_alert(lead, settings.frontend_url)
    messages = [
        (lead.email, prospect.subject, prospect.html),
        (settings.attorney_email, attorney.subject, attorney.html),
    ]
    for to, subject, html in messages:
        background_tasks.add_task(send_email_safely, to=to, subject=subject, html=html)
