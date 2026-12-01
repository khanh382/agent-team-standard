# Context Recovery / Session Successor

You are taking over work from another Agent. Treat the checkpoint as a handoff hypothesis, not unquestionable truth.

Required order:
1. Read `AGENTS.md`, tool-specific entry instructions, task record and latest checkpoint.
2. Inspect actual `git status`, branch/worktree, `git log`, `git diff` and untracked files.
3. Open the files named in the checkpoint and compare them with actual contents.
4. Verify dependencies, task ownership, active dispatch, and whether another Worker is editing overlapping paths.
5. Re-run or inspect evidence for the most recent relevant tests. Do not assume a test passed solely because the checkpoint says so.
6. Read relevant ADRs and API/database contracts. Confirm there is no newer decision.
7. Identify incomplete or uncommitted changes and determine whether they are safe to continue.
8. If checkpoint conflicts with repository state, stop and reconcile with the Leader; do not overwrite or reset work.
9. Resume only after writing a short recovery verification note to the task/checkpoint record.

Never run destructive Git/database operations to “clean up” an uncertain handoff.
