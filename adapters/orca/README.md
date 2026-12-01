# Orca Adapter

Orca is the preferred workspace/session/worktree layer in this starter. Use its structured orchestration only when it is available and enabled in the installed version. See `ORCHESTRATION_RUNBOOK.md`.

Do not make this repository depend on hard-coded Orca internals. Treat Orca as one adapter behind the control-plane contracts:
- create/track a run;
- create dependency-aware tasks;
- start supervised workers in isolated worktrees;
- receive status/completion/escalation messages;
- persist receipts and task/dispatch IDs;
- recover or retry a dispatch without allowing stale workers to overwrite current work.

If the installed Orca orchestration is unavailable, the team can still use the same task templates and Git worktree policy with manual dispatch. Record that orchestration is manual; do not pretend automated scheduling is active.
