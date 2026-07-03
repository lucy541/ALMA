# Design Document

Why the system is built the way it is. Each major decision has a full ADR in
[docs/adr/](docs/adr/); this document is the connected narrative.

## System overview

```
Prospect ──> Next.js public form (/) ──> FastAPI ──> Postgres (Supabase)
                                           │
                                           ├─ background: email prospect + attorney (Resend | console)
                                           └─ uploads/ (resume file on disk, path in DB)

Attorney ──> /login (JWT, httpOnly cookie) ──> /admin
             lead table · resume download · mark REACHED_OUT (audited)
```

## Key decisions

**Postgres on Supabase, SQLite fallback** ([ADR-001](docs/adr/001-hosted-postgres-supabase.md)).
A real production database without forcing Docker on the reviewer. The fallback
matters just as much: with `DATABASE_URL` unset the app runs on SQLite with
zero credentials, so a reviewer can clone and run in under two minutes. Every
external dependency in this repo follows that same pattern — the app always
boots, with features degrading cleanly rather than crashing.

**JWT + seeded attorney, httpOnly cookie** ([ADR-002](docs/adr/002-jwt-auth.md)).
Auth lives in one place — the API — instead of splitting session logic across
NextAuth on the frontend and a second guard on the backend. The token is set as
an httpOnly cookie (not localStorage) to keep it away from XSS, and Next.js
middleware redirects unauthenticated visits to /admin — UX only; the API guard
is the security boundary. For a single internal role, an identity provider
would be pure overhead; the swap path is documented in the ADR.

**Email behind an interface, sent in background** ([ADR-003](docs/adr/003-email-provider-abstraction.md)).
`EmailService` is a Protocol with two implementations: Resend (real) and a
console logger (default). Both emails are enqueued as FastAPI background tasks
after the lead is committed — an email-provider outage can never fail or slow a
lead submission, it only logs. This is the correct failure hierarchy for an
intake funnel: losing a notification is recoverable; losing a lead is not.

**One-way state machine, enforced server-side, audited.**
`PENDING → REACHED_OUT` is validated in the service layer (never the router,
never the client), with the lead row locked `FOR UPDATE` so concurrent clicks
can't double-transition. Every transition writes an append-only
`lead_state_events` row (who, what, when) in the same transaction — audit
trails are table stakes for legal-industry software.

**Uploads validated and streamed.** pdf/doc/docx only, 5MB cap enforced
incrementally while streaming to disk (never buffering the whole file in
memory), stored under a gitignored `uploads/` with only the path in the DB.

**Repo structured for AI coding agents** ([ADR-004](docs/adr/004-feature-sliced-repo-for-agents.md)).
This repo was built with coding agents, and its layout is part of the method:
`CLAUDE.md` context files at root and per subproject, feature slices instead of
layer trees, ~150-line files, grep-friendly naming, and a Makefile as the only
command vocabulary. Rationale and trade-offs in the ADR; process in
[AGENT_NOTES.md](AGENT_NOTES.md).

## Production changes

Swap local `uploads/` for S3/GCS presigned uploads; move background tasks to a
real queue (the enqueue call sites are already isolated); add refresh tokens +
rate limiting on login and the public form; malware-scan uploads; verified
sending domain; observability (structured request logging and metrics).
