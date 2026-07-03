# prompts/

Live-captured evidence of the agent workflow: scoped prompts fed to the coding
agent, and the notable cases where the agent produced wrong or subtly-bad code
that human review (an adversarial multi-agent review pass) caught before commit.

One file per step. These are captured as work happens, not reconstructed at the
end. Referenced by `AGENT_NOTES.md`.

- `step2-backend-db.md` — DB scaffold + migrations; the Supabase-URL crash story
- `step3-leads-slice.md` — leads CRUD + state machine; wrong-code candidates
