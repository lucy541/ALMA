# Lead Management App — Agent Guide

Lead intake + admin app for an immigration law firm. Prospects submit a form
with a resume; attorneys log in, review leads, and mark them REACHED_OUT.

**Source of truth:** `PLAN.md` (architecture + decisions). Do not redesign.
If something is ambiguous, stop and ask — do not guess.

## Repo map

```
backend/    FastAPI + SQLAlchemy + Alembic (Python 3.12, uv). See backend/CLAUDE.md
  app/
    main.py     app factory + router mounting ONLY
    config.py   pydantic-settings (reads .env)
    db.py       engine, session, Base
    leads/      feature slice: models, schemas, router, service
    auth/       feature slice: models, schemas, router, security
    email/      EmailService interface, console + resend providers, templates
  tests/        mirrors slices: test_leads.py, test_auth.py
  alembic/      migrations (one table per revision, COMMENT ON everything)
frontend/   Next.js App Router + TypeScript + Tailwind. See frontend/CLAUDE.md
  app/        page.tsx (public form), login/, admin/
  lib/        api.ts (typed client), auth.ts
  components/ lead-form.tsx, lead-table.tsx
docs/adr/   Architecture Decision Records
prompts/    agent session transcript excerpts (evidence, do not edit)
```

## Commands (the ONLY command vocabulary — never invent others)

```
make dev-api   # FastAPI with reload on :8000
make dev-web   # Next.js dev server on :3000
make migrate   # alembic upgrade head (Postgres or SQLite fallback)
make test      # backend pytest suite
make seed      # create the attorney user
make lint      # ruff (backend) + next lint (frontend)
```

## Conventions

- **Small files, one concern each, ~150 lines max.** Split before you exceed it.
- **Feature slices, not layers.** Everything about a feature lives in its folder.
- **Symbol names match filenames** (`service.py` in `leads/` defines lead service
  functions; `security.py` defines JWT/password helpers). No barrel files or
  `__init__.py` re-exports — the first grep must hit the definition.
- **Full type hints everywhere.** Pydantic schemas at every API edge.
- **Flat over nested.** Max 3 directory levels.
- **State machine is server-enforced:** `PENDING → REACHED_OUT`, one-way, in the
  service layer only. Every transition writes a `lead_state_events` audit row
  in the same transaction.
- **Every external service sits behind an interface with a no-key fallback:**
  email → console logger. The app must run with zero credentials
  (SQLite fallback when DATABASE_URL is unset).
- **Emails run as background tasks** — they log failures and never fail or
  block lead creation.
- **Uploads:** pdf/doc/docx only, ≤5MB, stored under `backend/uploads/`
  (gitignored), path kept in DB.
- **No secrets in the repo.** All config via env; `.env.example` lists every
  variable with a comment.
- Dependencies: only what PLAN.md lists. Do not add libraries without asking.

## Imported Claude Cowork project instructions
