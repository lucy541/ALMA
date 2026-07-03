"""HTML email templates for lead intake notifications."""

from dataclasses import dataclass
from html import escape

from app.leads.models import Lead


@dataclass(frozen=True)
class EmailTemplate:
    subject: str
    html: str


def _lead_name(lead: Lead) -> str:
    return f"{lead.first_name} {lead.last_name}"


def prospect_confirmation(lead: Lead) -> EmailTemplate:
    name = escape(_lead_name(lead))
    return EmailTemplate(
        subject="We received your immigration case inquiry",
        html=f"""
<p>Hi {escape(lead.first_name)},</p>
<p>Thank you for contacting ALMA. We received your inquiry and resume.</p>
<p><strong>Submission details</strong></p>
<ul>
  <li>Name: {name}</li>
  <li>Email: {escape(lead.email)}</li>
</ul>
<p>An attorney will review your information and follow up if there is a fit.</p>
""".strip(),
    )


def attorney_alert(lead: Lead, frontend_url: str) -> EmailTemplate:
    name = escape(_lead_name(lead))
    admin_url = escape(f"{frontend_url}/admin")
    return EmailTemplate(
        subject=f"New lead: {_lead_name(lead)}",
        html=f"""
<p>A new immigration lead was submitted.</p>
<p><strong>Lead details</strong></p>
<ul>
  <li>Name: {name}</li>
  <li>Email: {escape(lead.email)}</li>
  <li>State: {escape(lead.state.value)}</li>
</ul>
<p>Review the lead in the admin dashboard: <a href="{admin_url}">{admin_url}</a></p>
""".strip(),
    )
