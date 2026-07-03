# Implementation Playbook — Lead Management App

**How to use this doc:** feed the coding agent ONE step at a time (paste the step's prompt block). After each step, run the HITL gate yourself before allowing the next step. Never say "implement the whole plan."

Companion doc: `PLAN.md` (decisions + architecture). This doc is the execution script.

---

## 0. Ground rules for every agent session

Paste this preamble at the start of each session:

> You are implementing a pre-designed system. PLAN.md and CLAUDE.md are the source of truth — do not redesign, do not add features I didn't ask for, do not install dependencies beyond those listed. Small files (~150 lines max), one concern per file, full type hints, symbol names match filenames. If a decision is ambiguous, STOP and ask me instead of guessing. After each task, list the files you created/modified and wait.

Rules for me (human):

1. Review every diff before commit. Reject anything I can't explain.
2. Commits tagged `[agent]` or `[hand]`. Never batch unrelated changes.
3. Copy notable prompts + wrong outputs into `prompts/` **immediately**, not later.
4. Watch for the required "agent produced bad code" story — likely spots flagged per step below as ⚠️.
5. Checkpoint after Step 8 is non-negotiable: core must demo E2E before AI layer starts.

## 1. Pass/fail criteria (what the reviewer grades)

| Weight | Factor | Pass condition |
|---|---|---|
| 🔴 Critical | Core requirements | Form + resume upload, both emails, guarded admin list, PENDING→REACHED_OUT — all work E2E from README alone |
| 🔴 Critical | "You guide the agent" | Plan-first evidence, scoped prompts, review artifacts, wrong-code story, tagged commits |
| 🔴 Critical | 6-hour deadline | Submitted on time; core always shippable |
| 🟠 High | Runs-locally friction | Complete `.env.example`, console-email fallback, seed command, working README |
| 🟠 High | Design doc | Real trade-offs (JWT vs NextAuth, background emails, server-enforced state machine, prod-swap notes) |
| 🟠 High | Production signals | Tests (state machine, auth guard), upload validation, audit table, no secrets in repo |
| 🟡 Medium | Agent writeup + prompts/ | ½ page, honest split, live-captured transcripts |
| 🟡 Medium | Loom | 3–5 min tight E2E incl. both inboxes |
| 🟡 Medium | Security | httpOnly JWT cookie, guards on all admin endpoints, upload limits (5MB, pdf/doc/docx) |
| 🟢 Bonus | AI/RAG layer | Only if core is green; pgvector + cited answers |

## 2. Agent-optimized architecture (recap — details in PLAN.md §6)

- `CLAUDE.md` at root + `backend/` + `frontend/`: repo map, commands, conventions. Written in Step 1, BEFORE any code.
- Feature slices: `app/leads/`, `app/auth/`, `app/ai/`, `app/email/` — one task = one folder in context.
- `Makefile` is the only command vocabulary: `make dev-api`, `make dev-web`, `make test`, `make seed`, `make lint`.
- DB self-describing: `COMMENT ON` everything; enums in Postgres; JSONB for LLM output; append-only audit table.
- Every external service behind an interface with a no-key fallback (email→console, AI→disabled).

---

## 3. Implementation steps

Format per step: **Prompt** (paste to agent) → **Acceptance** → **🧑 HITL gate** (my review checklist).

### Step 1 — Repo skeleton + CLAUDE.md files (~20m) `[hand + agent]`

**Prompt:**
> Create the monorepo skeleton exactly as specified in PLAN.md §6: empty feature-slice folders, Makefile with targets dev-api/dev-web/test/seed/lint (backend: uv + uvicorn; frontend: npm), .env.example with every variable commented (DATABASE_URL, JWT_SECRET, RESEND_API_KEY, EMAIL_PROVIDER=console|resend, ANTHROPIC_API_KEY, EMBEDDINGS_API_KEY, ATTORNEY_EMAIL, FRONTEND_URL), .gitignore, and three CLAUDE.md files (root: repo map + commands + conventions; backend + frontend: ~20 lines each with stack, run/test commands, where things go). No application code yet.

**Acceptance:** `make` targets print sensible errors (nothing to run yet); tree matches PLAN.md §6.
**🧑 Gate:** read all three CLAUDE.md files line by line — they steer everything after; fix wording by hand (this is `[hand]` evidence). Init git, first commit.

### Step 2 — Backend scaffold + DB (~25m)

**Prompt:**
> In backend/: FastAPI app factory (main.py mounts routers, CORS for FRONTEND_URL), config.py with pydantic-settings, db.py with SQLAlchemy engine/session (DATABASE_URL; if unset, fall back to local SQLite for reviewer no-credential runs). Alembic init + first migration creating tables per PLAN.md §3: leads, users, lead_state_events, lead_chunks (pgvector — guard vector type so SQLite fallback skips it). COMMENT ON every table/column in the Postgres path. pyproject.toml with locked minimal deps.

**Acceptance:** `make dev-api` serves /docs; migration runs against Supabase AND SQLite fallback.
**🧑 Gate:** check migration SQL by eye — enum defined? comments present? cascade on lead_chunks? ⚠️ Watch: agents often skip the SQLite/pgvector guard — likely first "wrong code" candidate.

### Step 3 — Leads slice: model + CRUD + state machine (~35m)

**Prompt:**
> Implement app/leads/ per PLAN.md §3–4: schemas.py (Pydantic: LeadCreate multipart, LeadOut, LeadStateUpdate), service.py (create_lead: validate resume pdf/doc/docx ≤5MB, save to uploads/, insert row; transition_state: ONLY PENDING→REACHED_OUT allowed, anything else 422, write lead_state_events row with actor), router.py (POST /api/leads public; GET list w/ pagination + state filter, GET detail, PATCH state, GET resume download — these four behind auth dependency stub for now). Tests in tests/test_leads.py: create ok, bad file type rejected, oversize rejected, valid transition, invalid transition 422, reverse transition 422.

**Acceptance:** `make test` green; /docs shows endpoints.
**🧑 Gate:** ⚠️ Prime wrong-code spot: check transition logic can't go REACHED_OUT→PENDING and can't be set on create. Check the file is streamed/size-checked before full read. Confirm audit row written in same transaction.

### Step 4 — Auth slice (~30m)

**Prompt:**
> Implement app/auth/: users model already migrated; security.py (bcrypt hashing, JWT create/verify, OAuth2 password flow or simple JSON login), router.py POST /api/auth/login returning JWT set as httpOnly cookie AND in body, dependency get_current_user used by the four protected lead endpoints (replace stub). Seed script (make seed) creating attorney from env or default dev credentials. Tests: login ok, wrong password 401, protected endpoint without token 401, with token 200.

**Acceptance:** `make test` green; manual curl: no token → 401.
**🧑 Gate:** ⚠️ Watch: JWT secret hardcoded, token without expiry, or cookie missing httpOnly/samesite. Verify seed creds come from env, not committed.

### Step 5 — Email slice (~25m)

**Prompt:**
> Implement app/email/: service.py defines EmailService interface (send(to, subject, html)); console.py logs the full email; resend.py implements via Resend API; provider picked by EMAIL_PROVIDER env. templates.py: prospect confirmation + attorney new-lead alert (include lead fields + admin link). Wire into create_lead via FastAPI BackgroundTasks — email failure must log and never fail the request. Test with console provider asserting both emails triggered.

**Acceptance:** submit lead with EMAIL_PROVIDER=console → two emails in logs; with resend → two real emails.
**🧑 Gate:** ⚠️ Watch: agent sending emails synchronously in the request path, or letting a Resend exception 500 the submission. Kill both.

### Step 6 — Frontend: public lead form (~45m)

**Prompt:**
> In frontend/ (Next.js App Router + TypeScript + Tailwind): lib/api.ts typed client (base URL from env). app/page.tsx public lead form: first name, last name, email, resume file — client validation mirroring server rules, accessible labels/errors, submit → POST /api/leads multipart → success confirmation state (not a redirect). components/lead-form.tsx holds the form. Clean professional look, no component library.

**Acceptance:** E2E: fill form in browser → row in DB → 2 console emails.
**🧑 Gate:** try to break it — submit empty, wrong file type, 6MB file, double-click submit. Error states must be human-readable.

### Step 7 — Frontend: login + admin (~45m)

**Prompt:**
> app/login/page.tsx: email+password → /api/auth/login, cookie-based session, redirect to /admin. app/admin/page.tsx (guarded — middleware redirects unauthenticated to /login): components/lead-table.tsx listing name, email, resume download link, state badge, created date; filter by state; "Mark as reached out" button on PENDING rows calling PATCH and updating UI; logout. Handle 401 by redirecting to login.

**Acceptance:** full manual E2E of the required flow.
**🧑 Gate:** ⚠️ Watch: guard only in client-side JS (must be middleware/server), token in localStorage instead of cookie. Open /admin logged-out in incognito to verify.

### Step 8 — 🔴 CHECKPOINT: core freeze (~15m) `[hand]`

No agent. Me: run the whole flow from a fresh clone following only README-so-far. Fix gaps. Commit tag `core-complete`.
**Rule: if > 3.5h elapsed, SKIP Steps 9–10 (or do summary-only) and jump to Step 11.**

### Step 9 — AI layer: ingest pipeline (~35m)

**Prompt:**
> Implement app/ai/ per PLAN.md §4b: extract.py (pypdf/python-docx → leads.resume_text), summarize.py (Claude → structured JSON per schema: education[], work_history[], visa_relevant_flags[], summary — store in leads.ai_summary), embeddings.py (chunk resume_text ~500 tokens, prefix each chunk with lead full name, embed, insert lead_chunks). All steps run as one background task after lead creation; any failure logs and leaves fields null — NEVER blocks or fails lead creation. AIService disabled when ANTHROPIC_API_KEY unset. Show ai_summary in admin lead detail/expandable row.

**Acceptance:** submit lead with real PDF → summary visible in admin; chunks in DB; app still works with no API key.
**🧑 Gate:** ⚠️ Watch: unvalidated LLM JSON crashing the UI (require pydantic-validated parse w/ fallback), and background failure surfacing as 500.

### Step 10 — AI layer: RAG Q&A (~30m)

**Prompt:**
> rag.py + POST /api/leads/ask (JWT): embed question → pgvector cosine top-8 lead_chunks → prompt Claude with chunks + instruction to answer ONLY from context and cite lead ids → return {answer, cited_leads:[{id,name}]}. Admin UI: "Ask about your leads" box above the table, renders answer + cited leads as links. Empty/no-results answered honestly ("no matching leads").

**Acceptance:** "Which leads have advanced STEM degrees?" returns correct cited leads with 3+ seeded test leads.
**🧑 Gate:** ask a question about data that does NOT exist — must not hallucinate a lead. Check endpoint requires JWT.

### Step 11 — Docs (~40m) `[hand-directed, agent-drafted]`

**Prompt (one doc at a time, I edit each by hand after):**
> Draft README.md (run locally: prereqs, env setup incl. no-key fallback path, make targets, seed, test). Then DESIGN.md from PLAN.md decisions table + trade-offs, linking docs/adr/. Then the 5 ADRs (PLAN.md §6 list). Then AGENT_NOTES.md skeleton — I will write the ½-page usage story and wrong-code example MYSELF from prompts/ material.

**🧑 Gate:** I personally: fresh-clone-test the README, hand-write AGENT_NOTES.md narrative, curate prompts/, verify no secrets (`git log -p | grep -i key`), confirm commit tags tell the story.

### Step 12 — Recording + submit (~30m) `[hand]`

Loom script (3–5 min): public form submit with real PDF → show both emails (inbox: lucy541@ + lucy541+attorney@) → login → admin list w/ AI summary → mark REACHED_OUT (show audit trail if visible) → RAG question with cited answer → 20s repo tour (CLAUDE.md, ADRs, prompts/). Push, verify repo public in incognito, submit link.

---

## 4. Final pre-submit checklist

- [ ] Fresh clone + README-only run works (both no-key and full-key paths)
- [ ] All required features demoable
- [ ] Tests green (`make test`)
- [ ] No secrets in history
- [ ] AGENT_NOTES.md: writeup + wrong-code story + attribution
- [ ] prompts/ populated with real excerpts
- [ ] Commits tagged `[agent]`/`[hand]`
- [ ] Loom link + GitHub link submitted before hour 6
