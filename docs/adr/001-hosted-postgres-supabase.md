# ADR-001: Hosted Postgres (Supabase) with SQLite fallback

**Status:** Accepted

## Context

The assignment requires persistent storage and a production-style repo.
Reviewers must be able to run the app locally with minimal friction, ideally
with no credentials at all.

## Decision

Primary database is Postgres hosted on Supabase — a real production database
with native enums, citext, row comments, and transactional guarantees the state
machine relies on (`SELECT ... FOR UPDATE`). When `DATABASE_URL` is unset, the
app falls back to a local SQLite file so it runs with zero credentials.

## Alternatives considered

- **Docker Postgres:** most reproducible, but forces Docker on the reviewer.
- **Neon:** equivalent Postgres; Supabase won on the built-in dashboard (useful
  in the demo recording).
- **SQLite only:** zero friction but not credible as the production story; the
  fallback keeps the friction benefit without giving up real Postgres.

## Consequences

- Migrations are dialect-aware (native enums and citext on PG; CHECK constraints
  on SQLite) — slightly more migration code, verified by running tests on SQLite.
- The SQLite path is exercised by the whole test suite, so the fallback can't rot.
