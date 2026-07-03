# Step 3 — Leads slice (model + CRUD + state machine + tests)

## Scoped prompt (from IMPLEMENTATION.md Step 3)

> Implement app/leads/ per PLAN.md §3–4: schemas.py (Pydantic: LeadCreate
> multipart, LeadOut, LeadStateUpdate), service.py (create_lead: validate resume
> pdf/doc/docx ≤5MB, save to uploads/, insert row; transition_state: ONLY
> PENDING→REACHED_OUT allowed, anything else 422, write lead_state_events row
> with actor), router.py (POST /api/leads public; GET list w/ pagination + state
> filter, GET detail, PATCH state, GET resume download — these four behind auth
> dependency stub for now). Tests in tests/test_leads.py: create ok, bad file
> type rejected, oversize rejected, valid transition, invalid transition 422,
> reverse transition 422.

## Wrong-code candidates caught during implementation

### 1. Resume path stored relative to the wrong base (caught by a failing test)

First pass stored the resume path as `dest.relative_to(BACKEND_DIR)`. That
assumes uploads always live under `backend/`. The moment the test suite isolated
uploads to a temp dir (to avoid polluting the repo), `relative_to` raised
`ValueError: ... is not in the subpath of .../backend`. The test caught a real
brittleness, not just a test-setup issue.

**Fix:** store the path relative to `UPLOADS_DIR` (just the filename) and resolve
through a `resume_abs_path(lead)` service helper. Now uploads can live anywhere —
temp dir in tests, `backend/uploads/` in prod — with no stored-data change.

### 2. Cross-slice ORM ForeignKey that can't resolve

`LeadStateEvent.actor_user_id` was first declared `mapped_column(ForeignKey(
"users.id"))`. On the first transition test this raised
`NoReferencedTableError` — the `users` table isn't in the ORM metadata because
the User model is Step 4's auth slice. The ORM tried to resolve the FK target at
flush time and failed.

**Fix:** keep `actor_user_id` a plain UUID column in the leads model; the FK is
still enforced by the DB (migration 0003). This also respects the feature-slice
boundary — the leads model shouldn't import the auth model.

## Judgment calls (deliberate, flagged for human review)

- Added `python-multipart` to deps — required mechanism for FastAPI to parse the
  multipart upload the spec mandates (same category as `uvicorn[standard]`).
- Used a light email regex instead of Pydantic `EmailStr` to avoid pulling in
  the `email-validator` dependency, which PLAN.md does not list.
- Upload rejections use precise status codes: 400 (bad type / empty), 413 (too
  large); invalid state transition uses 422 as the plan mandates.
