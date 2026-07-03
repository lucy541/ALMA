# ALMA — Lead Management App

Lead intake and admin tool for an immigration law firm. Prospects submit a public
form with their resume; attorneys log in, review leads, download resumes, and
mark leads as reached out.

- **Backend:** FastAPI + SQLAlchemy + Alembic (Python 3.12, uv)
- **Frontend:** Next.js App Router + TypeScript + Tailwind
- **DB:** Postgres (Supabase) — automatic SQLite fallback with zero credentials
- **Email:** Resend — console-logger fallback with zero credentials

Design rationale: [DESIGN.md](DESIGN.md) · ADRs: [docs/adr/](docs/adr/) · Agent usage: [AGENT_NOTES.md](AGENT_NOTES.md)

## Run locally

Prerequisites: Python 3.12+, [uv](https://docs.astral.sh/uv/), Node 20+.

```bash
git clone <repo-url> && cd alma

# 1. Config — optional. The app runs with NO .env at all:
#    SQLite database, console emails.
cp .env.example .env   # then fill in what you have (see comments in the file)

# 2. Database schema
make migrate

# 3. Seed the attorney login (default: attorney@example.com / dev-password-change-me,
#    override via SEED_ATTORNEY_EMAIL / SEED_ATTORNEY_PASSWORD)
make seed

# 4. Run (two terminals)
make dev-api   # FastAPI on http://localhost:8000 (docs at /docs)
make dev-web   # Next.js on http://localhost:3000
```

First `make dev-web`? Run `cd frontend && npm install` once beforehand.

## Use it

1. Open http://localhost:3000 — submit the public form with a resume
   (pdf/doc/docx, max 5MB).
2. Both emails (prospect confirmation + attorney alert) appear — in the API
   terminal with the default console provider, or in real inboxes with
   `EMAIL_PROVIDER=resend` + `RESEND_API_KEY`.
3. Open http://localhost:3000/admin — log in with the seeded credentials.
4. Review leads, download resumes, click **Mark reached out** — a one-way
   PENDING → REACHED_OUT transition, enforced server-side and audited in
   `lead_state_events`.

## Tests & lint

```bash
make test   # backend pytest suite
make lint   # ruff + next lint
```
