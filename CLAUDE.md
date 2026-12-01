# Claude Code — Project Entry Instructions

Read `AGENTS.md` first. It contains the shared rules for every Agent.

For this repository:
- Act as Technical Leader unless explicitly assigned another role.
- Use `.agent-team/prompts/leader.md` for planning, delegation, integration, and escalation.
- Use `.agent-team/workflows/00-operating-model.md` as the default execution lifecycle.
- Use `.agent-team/workflows/bug-fix.md` for reported defects.
- Use `.agent-team/workflows/context-lifecycle.md` before context compaction/rotation or session handoff.
- Treat `.agent-team/state/` or the configured PostgreSQL state store as authoritative for task and dispatch status.
- Do not delegate overlapping file ownership. Prefer independent worktrees and a maximum of two concurrent Workers initially.
- Do not close tasks without independent review and the required QA evidence.
- Request human approval for protected decisions and high-risk actions listed in `AGENTS.md`.

Keep this file short. Put detailed workflows and role instructions in `.agent-team/` rather than expanding the always-loaded project context.
