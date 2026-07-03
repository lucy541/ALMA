# Canonical command set — the only commands used to run this repo.
.PHONY: help dev-api dev-web migrate test seed lint

help: ## List available targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

dev-api: ## Run FastAPI backend with hot reload on http://localhost:8000
	cd backend && uv run uvicorn app.main:app --reload --port 8000

dev-web: ## Run Next.js frontend on http://localhost:3000
	cd frontend && npm run dev

migrate: ## Apply database migrations (DATABASE_URL, or SQLite fallback when unset)
	cd backend && uv run alembic upgrade head

test: ## Run backend test suite
	cd backend && uv run pytest

seed: ## Create the seeded attorney user (idempotent)
	cd backend && uv run python -m app.seed

lint: ## Lint backend (ruff) and frontend (next lint)
	cd backend && uv run ruff check app tests
	cd frontend && npm run lint
