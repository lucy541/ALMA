"""HTTP routes for the leads slice. POST is public; the other four require auth.

Routers stay thin: parse the request, call the service, return a schema.
"""

from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth.deps import AuthedUser, get_current_user
from app.db import get_db
from app.email.service import enqueue_lead_created_emails
from app.leads.models import LeadState
from app.leads.schemas import LeadCreate, LeadOut, LeadPage, LeadStateUpdate
from app.leads.service import (
    create_lead,
    get_lead,
    list_leads,
    resume_abs_path,
    transition_state,
)

router = APIRouter(prefix="/api/leads", tags=["leads"])


@router.post("", response_model=LeadOut, status_code=201)
def create_lead_endpoint(
    background_tasks: BackgroundTasks,
    data: LeadCreate = Depends(LeadCreate.as_form),
    resume: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> LeadOut:
    lead = create_lead(db, data, resume)
    enqueue_lead_created_emails(background_tasks, lead)
    return LeadOut.model_validate(lead)


@router.get("", response_model=LeadPage)
def list_leads_endpoint(
    state: LeadState | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _user: AuthedUser = Depends(get_current_user),
) -> LeadPage:
    items, total = list_leads(db, state, limit, offset)
    return LeadPage(
        items=[LeadOut.model_validate(lead) for lead in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{lead_id}", response_model=LeadOut)
def get_lead_endpoint(
    lead_id: UUID,
    db: Session = Depends(get_db),
    _user: AuthedUser = Depends(get_current_user),
) -> LeadOut:
    return LeadOut.model_validate(get_lead(db, lead_id))


@router.patch("/{lead_id}", response_model=LeadOut)
def update_lead_state_endpoint(
    lead_id: UUID,
    body: LeadStateUpdate,
    db: Session = Depends(get_db),
    user: AuthedUser = Depends(get_current_user),
) -> LeadOut:
    return LeadOut.model_validate(transition_state(db, lead_id, body.state, actor_id=user.id))


@router.get("/{lead_id}/resume")
def download_resume_endpoint(
    lead_id: UUID,
    db: Session = Depends(get_db),
    _user: AuthedUser = Depends(get_current_user),
) -> FileResponse:
    lead = get_lead(db, lead_id)
    ext = Path(lead.resume_path).suffix
    return FileResponse(
        resume_abs_path(lead),
        media_type=lead.resume_mime,
        filename=f"resume_{lead.last_name}{ext}",
    )
