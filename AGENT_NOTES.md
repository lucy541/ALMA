# Agent Usage Notes

## Writeup (½ page)

**Tools used:** Claude Code (Opus) sessions for planning, implementation, and
review — including multi-agent adversarial review workflows that fan out
independent reviewer agents over each change and verify every finding before it
reaches me. The process was plan-first: PLAN.md (architecture + decisions) and
IMPLEMENTATION.md (12 scoped steps, each with a ready-to-paste prompt,
acceptance criteria, and a human review gate) were written **before** any agent
wrote code, and every coding prompt referenced those documents rather than
describing the app from scratch.

**Delegated to agents:** repo scaffolding, the feature slices (models, schemas,
routers, services), migrations, tests, frontend components, and first drafts of
documentation. **Kept for myself:** all design decisions, the CLAUDE.md
steering files, review of every diff at each step gate, the state-machine and
security rules, and the final edit of every document. The division was
deliberate: agents type faster than I do, but the decisions and the
verification are the parts that can't be delegated.

**Where an agent produced subtly bad code:** the public form component called
`event.currentTarget.reset()` *after* `await createLead(...)`. React nulls
`currentTarget` when the synchronous event dispatch ends, so on every
**successful** submission the reset threw a `TypeError` inside the `try`,
landed in the `catch`, and rendered "The form could not be submitted" — while
the lead was in fact created and both emails queued. Nothing surfaced in the
console (the throw was swallowed) and every request-level test passed, because
the API behavior was always correct. It was caught by driving the real UI in a
browser and diffing on-screen state against the network log: one
`201 Created`, two contradictory banners. Fix: capture
`const formElement = event.currentTarget` before the `await`. Full story with
code in [prompts/step6-frontend-form.md](prompts/step6-frontend-form.md).
Lesson: async React handlers must never touch `event.*` after an `await`, and
UI-level verification catches what request-level tests structurally cannot.

## Session transcripts

Representative prompt logs are in [prompts/](prompts/) — captured during the
sessions, not reconstructed afterward.

## Attribution

Per-area attribution (this NOTES file is the attribution record; commits made
from here on are additionally tagged `[agent]` or `[hand]`):

| Area | Origin |
|---|---|
| PLAN.md, IMPLEMENTATION.md | human-directed, agent-drafted, human-edited |
| CLAUDE.md steering files (root, backend, frontend) | agent-drafted, hand-tuned line by line |
| backend/app/** (slices, migrations), backend/tests/** | agent-generated per IMPLEMENTATION.md step prompts, human-reviewed at each gate |
| frontend/** (pages, components, lib, middleware) | agent-generated per step prompts, human-reviewed; post-review fixes logged in prompts/ |
| README.md, DESIGN.md, docs/adr/** | agent-drafted from PLAN.md decisions, human-edited |
| prompts/** | captured live during sessions (evidence, unedited) |
| Design decisions, state-machine rules, security review, final doc edits | human |
