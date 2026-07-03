# ADR-002: JWT auth with a seeded attorney user

**Status:** Accepted

## Context

The admin UI must be guarded. There is exactly one internal role (attorney) and
no user-management requirements.

## Decision

The FastAPI backend owns auth end to end: `POST /api/auth/login` verifies a
PBKDF2-hashed password and issues an HS256 JWT, delivered as an **httpOnly,
SameSite cookie** — never stored in localStorage, so it is unreachable from
injected scripts. Every protected endpoint depends on `get_current_user`;
Next.js middleware additionally redirects unauthenticated `/admin` visits to
`/login` (UX only — the API guard is the security boundary). The attorney user
is created by an idempotent `make seed` reading credentials from env.

JWT signing/verification is ~70 lines of stdlib (`hmac`, `hashlib`, `json`)
rather than a `python-jose`/`passlib` dependency — the algorithm is pinned,
tokens expire, and comparisons are constant-time.

## Alternatives considered

- **NextAuth/Auth.js:** splits auth across two apps; the API would still need
  its own token validation. More surface, no benefit for one role.
- **HTTP Basic:** trivial, but no logout/expiry semantics and looks careless in
  a production-style repo.

## Consequences

- Production would add refresh tokens, login rate limiting, and likely an IdP;
  the seams (security.py, deps.py) isolate that change.
