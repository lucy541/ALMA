# backend/ — FastAPI service

Stack: Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, pydantic-settings, pytest.
Deps managed with **uv** (`pyproject.toml`); run everything via `uv run`.

Run:   `make dev-api` (from repo root) — uvicorn on :8000, docs at /docs
Test:  `make test` — pytest against tests/
Seed:  `make seed` — creates attorney user from env vars

Where things go:
- `app/main.py` — app factory + router mounting only; no logic
- `app/config.py` — all settings; nothing else reads os.environ
- `app/db.py` — engine/session/Base; SQLite fallback when DATABASE_URL unset
- `app/<feature>/` — models.py, schemas.py, router.py, service.py per slice
- Business rules (state machine, validation) live in `service.py`, never in routers
- `tests/test_<feature>.py` mirrors each slice

Rules:
- Full type hints; Pydantic schema on every request/response
- Routers stay thin: parse → call service → return schema
- All lead state transitions go through the service and write an audit row
- Migrations: enums as Postgres types, COMMENT ON every table/column,
  guard Postgres-only features (citext, native enums) so SQLite fallback works

