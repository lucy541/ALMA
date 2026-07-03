# frontend/ — Next.js app

Stack: Next.js (App Router), TypeScript, Tailwind CSS. No component library.
Package manager: npm.

Run:  `make dev-web` (from repo root) — dev server on :3000
Lint: `make lint`

Pages:
- `app/page.tsx` — public lead form (name, email, resume upload)
- `app/login/page.tsx` — attorney login
- `app/admin/page.tsx` — guarded lead table (middleware redirects to /login)

Where things go:
- `lib/api.ts` — the ONLY place that calls the backend; typed client,
  base URL from `NEXT_PUBLIC_API_URL`
- `components/` — presentational components (lead-form.tsx, lead-table.tsx)
- Auth guard lives in middleware (server-side), never client-JS-only

Rules:
- TypeScript strict; no `any`
- Client validation mirrors server rules (pdf/doc/docx, ≤5MB) but the server
  is authoritative
- JWT lives in an httpOnly cookie — never localStorage
- Accessible forms: labels tied to inputs, human-readable error text
- Handle 401 from any admin call by redirecting to /login

