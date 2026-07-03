# Lead Management App — Implementation Plan

Take-home for immigration law firm. **6-hour clock starts when we begin implementation** — this plan is pre-work.

> **Scope note (final submission):** the optional AI/RAG layer sketched below
> (resume summarization, pgvector, `lead_chunks`, `/api/leads/ask`) was
> deliberately descoped during execution — per this plan's own checkpoint rule
> (§8) — to keep the deliverable focused on the required core within the time
> budget. Sections mentioning it are retained as evidence of the original plan.

Core evaluation signal: *you guide the agent, not the agent guides you*. Every section below is a decision made **before** touching the agent. The agent executes; we direct, review, and correct.

---

## 1. Decisions (made upfront, by me)

| Decision | Choice | Why |
|---|---|---|
| Database | **Hosted Postgres (Supabase or Neon)** | Real production DB, no Docker friction for reviewer. SQLAlchemy + `DATABASE_URL` env var; falls back to local SQLite if no URL set, so the repo still runs with zero credentials. |
| Email | **Resend** | Free tier, 5-min setup, clean API. Abstracted behind an `EmailService` interface with a console-logger fallback (`EMAIL_PROVIDER=console`) so reviewers without a key still see the flow. |
| Auth | **JWT + seeded attorney user** | Self-contained, easy to demo, shows auth fundamentals. FastAPI issues token on `POST /auth/login`; Next.js stores it (httpOnly cookie) and guards `/admin`. |
| Repo | **Monorepo: `backend/` + `frontend/`** | One repo as required. `docker-compose.yml` optional convenience, but plain `uvicorn` + `npm run dev` is the documented path. |
| Resume storage | **Local disk (`uploads/`), path in DB** | S3 is overkill for the assignment; the design doc will note the S3 swap for production. Validate type (pdf/doc/docx) + size (5MB). |
| DB host | **Supabase** (settles open question 1) | Postgres + **pgvector** built in — one database serves both CRUD and RAG. Dashboard is demo-friendly for the Loom. |
| LLM | **Anthropic API (Claude)** | Resume summarization + RAG answers. Behind an `AIService` interface with a `disabled` fallback so the app runs without a key. |
| AI scope | **Phase 2, only after core is green** | Requirements are pass/fail; AI layer is the showcase. Core first, always shippable. |

## 2. Architecture

```
Prospect ──> Next.js public form (/)  ──> FastAPI ──> Postgres
                                            │
                                            ├──> Resend: email to prospect (confirmation)
                                            ├──> Resend: email to attorney (new lead alert)
                                            └──> uploads/ (resume file)

Attorney ──> Next.js /login ──> JWT ──> /admin (lead list, mark REACHED_OUT)
```

- Emails sent via FastAPI **BackgroundTasks** — submission returns fast, email failure never blocks lead creation (log + continue).
- State machine: `PENDING → REACHED_OUT`, one-way, enforced server-side.

## 3. Data model — designed for both CRUD and AI agents

Principles: self-describing schema (agents and RAG both benefit), `COMMENT ON` every table/column (readable via introspection — an agent connected to the DB understands it without docs), enums as Postgres types (invalid states unrepresentable), timestamps everywhere (audit trail = legal-firm hygiene), UUIDs (safe to expose publicly).

**leads**
- `id` UUID pk, `first_name`, `last_name`, `email` (citext, indexed)
- `resume_path`, `resume_mime`, `resume_text` TEXT — extracted once at ingest; raw text kept so re-embedding/re-summarizing never re-parses the file
- `state` Postgres enum: `PENDING` | `REACHED_OUT` (default PENDING)
- `ai_summary` JSONB — structured LLM output (education, work history, visa-relevant flags); JSONB so the UI renders fields without schema migrations when the prompt evolves
- `created_at`, `updated_at`

**lead_state_events** — append-only audit log: `lead_id`, `from_state`, `to_state`, `actor_user_id`, `created_at`. Legal firms need who-did-what-when; also demos production thinking cheaply.

**lead_chunks** (RAG)
- `id`, `lead_id` FK cascade, `chunk_index`, `content` TEXT, `embedding` vector(1536), `metadata` JSONB (source: resume/summary)
- HNSW index on `embedding`; chunks carry lead name in content prefix so retrieved chunks are self-contained (no join needed at answer time → fewer tokens per RAG call)

**users** (attorneys)
- `id`, `email`, `hashed_password`, `created_at` — one seeded via script/migration.

Why this is "optimal for AI agents": one migration file per table with comments = agent reads schema in one file; `resume_text` + `ai_summary` cached in-row = no reprocessing pipelines; audit table is append-only = agents can write to it without transition-logic risk; JSONB for LLM output = prompt iteration without migrations.

## 4. API surface

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/api/leads` | public | Create lead (multipart: fields + resume). Triggers both emails. |
| GET | `/api/leads` | JWT | List leads (pagination, optional state filter) |
| GET | `/api/leads/{id}` | JWT | Lead detail |
| PATCH | `/api/leads/{id}` | JWT | Update state → REACHED_OUT (reject invalid transitions with 422) |
| GET | `/api/leads/{id}/resume` | JWT | Download resume |
| POST | `/api/auth/login` | public | Issue JWT |
| POST | `/api/leads/ask` | JWT | **RAG Q&A**: embed question → pgvector similarity search over lead_chunks → Claude answers with lead citations |

## 4b. AI layer (Phase 2 — only after core requirements pass)

Ingest (on lead submit, background task):
1. Extract text (pypdf / python-docx) → `leads.resume_text`
2. Claude generates structured summary → `leads.ai_summary` (shown in admin detail)
3. Chunk + embed → `lead_chunks` (embeddings via Voyage or OpenAI embedding endpoint)

Query (`/api/leads/ask`): embed question → top-k cosine search → prompt Claude with chunks → answer + cited lead IDs → admin UI renders answer with links to leads. Example demo question: *"Which leads have advanced STEM degrees?"*

Failure mode: every AI step is fire-and-forget — extraction or LLM failure never blocks lead creation; `ai_summary` just stays null and UI shows "processing unavailable".

## 5. Frontend pages

- `/` — public lead form. Client + server validation, file upload, success confirmation.
- `/login` — attorney login.
- `/admin` — guarded lead table: name, email, resume link, state, created date; "Mark as reached out" button; filter by state.

## 6. Repo structure — optimized for AI agents & token economy

Design principles (these go in DESIGN.md too — they're a differentiator):

1. **Context files at every level.** Root `CLAUDE.md` (symlinked as `AGENTS.md`) holds the repo map, canonical commands, and conventions. A short one per subproject. The agent reads ~80 lines instead of exploring; every session starts oriented, zero discovery tokens.
2. **Feature-sliced, not layer-sliced.** Everything about `leads` lives in one folder (router + schemas + service). One feature change = one folder in context, not 4 parallel trees.
3. **Small files, one concern each (~150 lines max).** A `Read` costs tokens proportional to file size; agents re-read files constantly. Ten 100-line files beat two 500-line files.
4. **Grep-friendly naming.** Symbol names match filenames (`lead_service.py` defines `LeadService`). No barrel files / `__init__` re-exports that hide where things live — first grep hits the definition.
5. **Flat > nested.** Max 3 levels deep. Deep nesting burns tokens on path plumbing and wrong-guess reads.
6. **Self-documenting boundaries.** Full type hints + Pydantic schemas at every edge = the agent never reads callers to infer a contract.
7. **One canonical command set.** `Makefile` with `make dev-api`, `make dev-web`, `make test`, `make seed`. Agent never invents commands; failures are reproducible.
8. **`.env.example` exhaustive** — every var, with comment. No config archaeology.

```
├── CLAUDE.md              # repo map, commands, conventions (agent's entry point)
├── AGENTS.md              # symlink → CLAUDE.md (tool-agnostic)
├── Makefile               # dev-api, dev-web, test, seed, lint
├── .env.example
├── backend/
│   ├── CLAUDE.md          # ~20 lines: stack, run/test cmds, where things go
│   ├── app/
│   │   ├── main.py        # app factory + router mounting only
│   │   ├── config.py      # pydantic-settings, reads .env
│   │   ├── db.py          # engine, session, Base
│   │   ├── leads/         # ← feature slice
│   │   │   ├── models.py, schemas.py, router.py, service.py
│   │   ├── auth/
│   │   │   ├── models.py, schemas.py, router.py, security.py
│   │   ├── ai/            # ← Phase 2 slice
│   │   │   ├── extract.py     # resume → text
│   │   │   ├── summarize.py   # Claude structured summary
│   │   │   ├── embeddings.py  # chunk + embed
│   │   │   └── rag.py         # /leads/ask pipeline
│   │   └── email/
│   │       ├── service.py     # provider interface
│   │       ├── resend.py, console.py
│   │       └── templates.py   # both email bodies
│   ├── tests/             # mirrors slices: test_leads.py, test_auth.py
│   ├── alembic/
│   └── pyproject.toml
├── frontend/
│   ├── CLAUDE.md
│   ├── app/               # page.tsx, login/, admin/
│   ├── lib/               # api.ts (typed client), auth.ts
│   └── components/        # lead-form.tsx, lead-table.tsx
├── docs/
│   ├── adr/               # Architecture Decision Records, one per decision
│   │   ├── 001-hosted-postgres-supabase.md
│   │   ├── 002-jwt-auth.md
│   │   ├── 003-email-provider-abstraction.md
│   │   ├── 004-feature-sliced-repo-for-agents.md
│   │   └── 005-rag-pgvector.md
│   └── architecture.md    # diagram + data flow
├── README.md              # how to run locally
├── DESIGN.md              # design decisions doc (links to ADRs)
├── AGENT_NOTES.md         # agent usage writeup + attribution
└── prompts/               # session transcripts / prompt log excerpts
```

Order of operations: **CLAUDE.md files get written first, before any agent coding session** — they're the steering mechanism, and writing them first is itself evidence of "I guide the agent."

## 7. Agent workflow (the part they're really grading)

**Rule: I decide, the agent types.** Concretely:

1. **This plan exists before any agent session.** First prompt to the coding agent will paste the relevant plan section and say "implement exactly this," not "build me a lead app."
2. **One scoped task per prompt** — e.g. "implement the leads router per section 4, transitions enforced in service layer" — never "do the backend."
3. **Review every diff before commit.** I read the code; anything I don't understand gets rejected or explained.
4. **Commit attribution:** each commit message tagged `[agent]` or `[hand]`; NOTES file summarizes split.
5. **Capture the "agent got it wrong" story as it happens** — the writeup requires one concrete example of wrong/subtly-bad agent code and how I caught it. Likely candidates to watch for: state transition allowed in reverse, email send blocking the request, JWT stored in localStorage, missing file-type validation. Log it the moment it occurs.
6. **Save prompt excerpts** into `prompts/` as we go, not reconstructed at the end.

**Delegated to agent:** boilerplate (models, schemas, routers, form components, table UI), tests scaffolding, README drafts.
**Hand-written / hand-directed:** this plan, DESIGN.md reasoning, state machine rules, security review, final edit of all docs.

## 8. Execution order (6h budget)

| Phase | Time | Deliverable |
|---|---|---|
| 0. Setup | 30m | Repo, CLAUDE.md files, Supabase project (pgvector on), Resend + Anthropic keys, scaffold |
| 1. Backend core | 70m | Models + comments, migrations, leads CRUD, state machine + audit events, tests |
| 2. Auth | 35m | JWT login, protected routes, seeded attorney |
| 3. Email | 25m | Resend integration + console fallback, both emails on submit |
| 4. Frontend public form | 50m | Form + upload + validation + success state |
| 5. Frontend admin | 50m | Login page, lead table, mark-reached-out |
| — CHECKPOINT — | | Core requirements demoable E2E. If behind schedule, cut Phase 6 to summary-only or skip. |
| 6. AI layer | 60m | Resume extract → summary → embeddings; /leads/ask + admin Q&A box |
| 7. Docs & polish | 40m | README, DESIGN.md, ADRs, AGENT_NOTES.md, prompts/ |
| 8. Recording & submit | 30m | Loom E2E walkthrough (incl. RAG demo), push, submit link |
| Buffer | ~30m | Absorbed by whatever runs over |

Hard rule: **the checkpoint is non-negotiable** — a submitted app that meets all requirements beats an unfinished app with a half-working RAG demo.

## 9. Deliverables checklist

- [ ] Public GitHub repo
- [ ] README: run locally (backend, frontend, env vars, seed user)
- [ ] DESIGN.md + docs/adr/: why these choices (DB, email, auth, state machine, RAG, agent-optimized repo)
- [ ] AGENT_NOTES.md: ½-page writeup + attribution + the "wrong code" story
- [ ] prompts/: transcript excerpts
- [ ] Loom recording: submit lead → both emails → login → list → mark reached out
- [ ] Submit GitHub link within 6h

## 10. Open questions (decide before starting the clock)

1. ~~Supabase or Neon?~~ **Settled: Supabase** (pgvector + dashboard).
2. Resend free tier only sends to your own verified email — plan the demo so prospect email = your address, attorney email = alias (lucy541+attorney@gmail.com).
3. Python deps: `uv` (modern, fast) or plain `pip + requirements.txt` (zero reviewer friction)?
4. Any UI polish target? Tailwind + shadcn/ui is fast and looks professional; plain Tailwind is faster.
5. Embeddings provider: Voyage (Anthropic-recommended) or OpenAI `text-embedding-3-small` (more common, one more key)?
