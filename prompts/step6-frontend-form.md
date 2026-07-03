# Step 6/7 — Frontend (public form + admin)

## Scoped prompt (from IMPLEMENTATION.md Step 6)

> In frontend/ (Next.js App Router + TypeScript + Tailwind): lib/api.ts typed
> client (base URL from env). app/page.tsx public lead form: first name, last
> name, email, resume file — client validation mirroring server rules,
> accessible labels/errors, submit → POST /api/leads multipart → success
> confirmation state (not a redirect). components/lead-form.tsx holds the form.

## ⚠️ Wrong-code story — success and failure banners shown at the same time

**Symptom (caught in a driven browser E2E, not by tests):** submitting the form
produced exactly one `POST /api/leads → 201 Created` on the network tab, yet the
UI simultaneously showed the success banner ("Received inquiry for Marie
Curie…") **and** the error "The form could not be submitted. Please try again."

**The agent-written code** (`components/lead-form.tsx`):

```tsx
const lead = await createLead({ ... });
setCreatedLead(lead);
...
event.currentTarget.reset();   // ← BUG
```

**Root cause:** React nulls `event.currentTarget` as soon as the synchronous
event dispatch ends. After the `await`, `event.currentTarget` is `null`, so
`.reset()` throws `TypeError` — *inside the `try`*, on the success path. The
`catch` block then rendered its generic fallback error even though the lead was
created and both emails were queued. Subtle because: the network call succeeds,
nothing hits the console (the throw is swallowed by the catch), and unit-level
reasoning about the handler looks correct.

**How it was caught:** driving the real UI (fill form → attach PDF → submit)
and diffing the on-screen state against the network log: one 201, two
contradictory banners.

**Fix:** capture the element before the await —

```tsx
const formElement = event.currentTarget;  // still non-null here
try {
  const lead = await createLead({ ... });
  ...
  formElement.reset();
```

Re-verified in the browser: success banner only, form fields and file input
fully reset.

**Lesson:** async React event handlers must never touch `event.*` after an
`await`. UI-level E2E catches what request-level tests can't — the API was
always fine; only the rendered state was wrong.
