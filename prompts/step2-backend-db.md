# Step 2 — Backend scaffold + DB

## Scoped prompt (from IMPLEMENTATION.md Step 2)

> In backend/: FastAPI app factory (main.py mounts routers, CORS for FRONTEND_URL),
> config.py with pydantic-settings, db.py with SQLAlchemy engine/session
> (DATABASE_URL; if unset, fall back to local SQLite for reviewer no-credential
> runs). Alembic init + first migration creating tables per PLAN.md §3: leads,
> users, lead_state_events, lead_chunks (pgvector — guard vector type so SQLite
> fallback skips it). COMMENT ON every table/column in the Postgres path.
> pyproject.toml with locked minimal deps.

## ⚠️ Wrong-code story #1 — Supabase connection string crashes at import

**What the agent wrote** (`app/db.py`, first pass):

```python
def get_database_url() -> str:
    return settings.database_url or SQLITE_FALLBACK_URL   # passed through verbatim

engine = create_engine(get_database_url(), connect_args=...)
```

**How it was caught:** an adversarial review pass reproduced the failure in the
project venv. The Supabase dashboard hands out a connection string of the form
`postgresql://user:pass@host:5432/postgres` (no `+psycopg` suffix). SQLAlchemy
resolves a bare `postgresql://` to its **default psycopg2 driver**, but only
psycopg 3 is installed — so `make migrate` dies with:

```
ModuleNotFoundError: No module named 'psycopg2'
```

The legacy `postgres://` scheme (also emitted by some hosts) fails even harder
with `NoSuchModuleError: Can't load plugin: sqlalchemy.dialects:postgres`, and
`is_postgres()`'s `startswith("postgresql")` misclassified it into the SQLite
`connect_args` branch. Net effect: a reviewer pasting the exact string their
dashboard shows gets an error that looks like a broken dependency install — the
precise "runs-locally friction" the rubric marks as High risk.

**The fix** — normalize the scheme in one place:

```python
if url.startswith("postgres://"):
    url = url.replace("postgres://", "postgresql+psycopg://", 1)
elif url.startswith("postgresql://"):
    url = url.replace("postgresql://", "postgresql+psycopg://", 1)
```

Re-verified by running `alembic upgrade head` against a real Postgres 16 +
pgvector using a bare `postgresql://` URL — now succeeds.

## Other review findings fixed the same pass

- **SQLite FK enforcement off by default** → added a `connect` event listener
  issuing `PRAGMA foreign_keys=ON`, so the fallback DB rejects orphan rows the
  same way Postgres does (verified: orphan insert now raises `IntegrityError`).
- **Two identically-named CHECK constraints** on `lead_state_events` (both
  `lead_state`) would be silently mishandled by Alembic batch mode → gave each
  column its own named check (`ck_lead_state_events_from_state`/`_to_state`).
- **CORS broke on a trailing slash** in `FRONTEND_URL` → normalized with a
  pydantic field validator (`rstrip("/")`).

**Lesson:** the "no-credential SQLite fallback" is the happy path everyone tests;
the real production DB (Supabase Postgres) is the path that had three latent
divergences. Test both dialects on every DB change.
