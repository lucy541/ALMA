# ADR-004: Repository layout optimized for AI coding agents

**Status:** Accepted

## Context

This repo was built with coding agents doing most of the typing under human
direction (see AGENT_NOTES.md). Agents pay a token cost for every file they
read and every wrong guess about where code lives. The layout is designed to
minimize that cost — which turns out to produce a layout humans like too.

## Decision

1. **Context files first.** Root `CLAUDE.md` (symlinked `AGENTS.md`) carries
   the repo map, the command vocabulary, and conventions; `backend/` and
   `frontend/` each have a ~20-line one. An agent starts oriented instead of
   exploring. These were written before any application code.
2. **Feature slices, not layers.** `app/leads/`, `app/auth/`, and `app/email/`
   each contain their own models/schemas/router/service. One task touches one
   folder — prompts stay scoped, diffs stay reviewable.
3. **Small files (~150 lines), one concern each.** Reads are cheap and
   re-reads (agents re-read constantly) stay cheap.
4. **Grep-friendly naming, no re-export indirection.** Symbols match
   filenames; the first grep hits the definition, not a barrel file.
5. **Makefile as the only command vocabulary.** `make dev-api|dev-web|migrate|
   test|seed|lint` — agents never invent commands, failures reproduce exactly.
6. **Self-describing edges.** Full type hints, Pydantic at every API boundary,
   `COMMENT ON` for every table/column — contracts are readable without
   reading callers, including by an agent introspecting the live DB.

## Consequences

- Slight duplication across slices (e.g., each has small `schemas.py`) —
  accepted; the isolation is the point.
- The layout doubles as onboarding docs for humans; conventions are enforced
  by review rather than tooling.
