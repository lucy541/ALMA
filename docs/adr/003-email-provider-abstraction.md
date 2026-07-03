# ADR-003: Email behind an interface, sent as background tasks

**Status:** Accepted

## Context

Submitting a lead must trigger two emails (prospect confirmation, attorney
alert). Email providers fail, rate-limit, and require API keys the reviewer may
not have. A lead submission must never fail because of email.

## Decision

`EmailService` is a Protocol with two implementations selected by
`EMAIL_PROVIDER`: `resend` (real delivery via Resend's API) and `console`
(logs the full email to stdout — the zero-credential default). Both messages
are enqueued via FastAPI `BackgroundTasks` **after** the lead transaction
commits; `send_email_safely` catches and logs every exception.

Failure hierarchy, made explicit: losing a notification is recoverable (the
lead is visible in the admin), losing a lead is not.

## Alternatives considered

- **SendGrid/SES:** heavier onboarding; Resend's free tier and API are ideal
  for a take-home. The Protocol makes the swap a one-file change.
- **SMTP + Mailtrap:** viable, but the console provider gives reviewers the
  same visibility with zero accounts.
- **Synchronous send in the request:** simpler, but couples submission latency
  and success to a third party. Rejected outright.

## Consequences

- Delivery is at-most-once; a crash between commit and send drops the email.
  Production moves the enqueue call sites (already isolated) to a real queue.
- Resend's sandbox sender only delivers to the account owner's address — demo
  uses a `+attorney` alias so both emails land in one inbox.
