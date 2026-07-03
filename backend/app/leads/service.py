"""Business logic for the leads slice: creation, listing, and the state machine.

The one-way PENDING -> REACHED_OUT rule and resume validation live here, never
in the router.
"""

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import BACKEND_DIR
from app.leads.models import Lead, LeadState, LeadStateEvent
from app.leads.schemas import LeadCreate

# Resumes live under backend/uploads/ (gitignored). Stored paths are relative
# to this dir, so tests can point it elsewhere without touching stored data.
UPLOADS_DIR = BACKEND_DIR / "uploads"
MAX_RESUME_BYTES = 5 * 1024 * 1024
_CHUNK = 1024 * 1024
_ALLOWED_EXT = {".pdf", ".doc", ".docx"}
_EXT_MIME = {
    ".pdf": "application/pdf",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def resume_abs_path(lead: Lead) -> Path:
    """Absolute path of a lead's resume on disk. resume_path is stored relative
    to UPLOADS_DIR, so this resolves correctly wherever uploads live."""
    return UPLOADS_DIR / lead.resume_path


def _save_resume(resume: UploadFile) -> tuple[str, str]:
    """Validate type, stream to disk with an incremental size guard, and return
    (path_relative_to_uploads_dir, mime). Never loads the whole file into memory."""
    ext = Path(resume.filename or "").suffix.lower()
    if ext not in _ALLOWED_EXT:
        raise HTTPException(400, "Unsupported file type. Allowed: pdf, doc, docx.")

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    dest = UPLOADS_DIR / f"{uuid.uuid4().hex}{ext}"
    size = 0
    resume.file.seek(0)
    with dest.open("wb") as out:
        while chunk := resume.file.read(_CHUNK):
            size += len(chunk)
            if size > MAX_RESUME_BYTES:  # abort before writing an oversize file
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(413, "File too large. Maximum size is 5MB.")
            out.write(chunk)
    if size == 0:
        dest.unlink(missing_ok=True)
        raise HTTPException(400, "Uploaded file is empty.")

    mime = resume.content_type or _EXT_MIME[ext]
    return dest.name, mime


def create_lead(db: Session, data: LeadCreate, resume: UploadFile) -> Lead:
    rel_path, mime = _save_resume(resume)
    lead = Lead(
        first_name=data.first_name,
        last_name=data.last_name,
        email=data.email,
        resume_path=rel_path,
        resume_mime=mime,
        state=LeadState.PENDING,  # server-set; the client can never choose state
    )
    db.add(lead)
    try:
        db.commit()
    except Exception:  # keep disk and DB consistent if the insert fails
        db.rollback()
        (UPLOADS_DIR / rel_path).unlink(missing_ok=True)
        raise
    db.refresh(lead)
    return lead


def list_leads(
    db: Session, state: LeadState | None, limit: int, offset: int
) -> tuple[list[Lead], int]:
    where = [Lead.state == state] if state is not None else []
    total = db.execute(
        select(func.count()).select_from(Lead).where(*where)
    ).scalar_one()
    items = list(
        db.execute(
            select(Lead).where(*where).order_by(Lead.created_at.desc()).limit(limit).offset(offset)
        ).scalars()
    )
    return items, total


def get_lead(db: Session, lead_id: uuid.UUID) -> Lead:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(404, "Lead not found.")
    return lead


def transition_state(
    db: Session, lead_id: uuid.UUID, target: LeadState, actor_id: uuid.UUID | None
) -> Lead:
    """Only PENDING -> REACHED_OUT is legal; anything else is a 422. The state
    change and its audit row commit in a single transaction.

    The lead row is locked FOR UPDATE before the check so two concurrent PATCHes
    can't both pass the guard and write duplicate audit rows (no-op on SQLite,
    which serializes writes anyway; real on Postgres)."""
    lead = db.execute(
        select(Lead).where(Lead.id == lead_id).with_for_update()
    ).scalar_one_or_none()
    if lead is None:
        raise HTTPException(404, "Lead not found.")
    if lead.state != LeadState.PENDING or target != LeadState.REACHED_OUT:
        raise HTTPException(
            422,
            f"Invalid transition {lead.state.value} -> {target.value}. "
            "Only PENDING -> REACHED_OUT is allowed.",
        )
    lead.state = target
    db.add(
        LeadStateEvent(
            lead_id=lead.id,
            from_state=LeadState.PENDING,
            to_state=target,
            actor_user_id=actor_id,
        )
    )
    db.commit()
    db.refresh(lead)
    return lead
