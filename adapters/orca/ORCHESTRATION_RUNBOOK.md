# Orca Orchestration Runbook

> **Version-sensitive:** Orca's official documentation currently labels orchestration as Experimental. Verify the installed CLI and runtime before each rollout. Do not use retired legacy commands.

## 1. Preflight

```bash
orca status --json
orca skills get orchestration --full
```

- Confirm the running Orca runtime is reachable.
- Read the full orchestration skill returned by the installed version.
- Confirm orchestration is enabled in the applicable experimental/settings area.
- Confirm supported agents on the execution host (Claude Code/OpenCode) and verify model availability there.
- Confirm repository is a Git repository and the chosen base branch is clean.
- Confirm worker permissions and worktree location.

If `orca status --json` fails, stop; do not assume orchestration commands will work.

## 2. Preferred supervised lifecycle (illustrative current documented shape)

Use the installed skill output as authoritative for exact flags. Current documented flow is structurally:

```bash
orca orchestration run-create --objective "Deliver the approved task batch" --json
orca orchestration task-create --spec "Task spec with scope, acceptance and tests" --task-title "Implement isolated module" --json
orca orchestration worker-start --task TASK_ID --worktree new-child --name worker-name --agent opencode --setup run --json
```

An alternative Worker can use Claude where appropriate:

```bash
orca orchestration worker-start --task TASK_ID --worktree new-child --name reviewer-or-researcher --agent claude --setup run --json
```

Model overrides use opaque model IDs accepted by the local runtime. Discover the exact model ID from the tool/provider installed on that host; never guess or copy an ID from another account. Use the appropriate OpenCode agent/profile if the worker is OpenCode-based.

## 3. Message and completion contract

For supervised dispatches:
- Keep both `taskId` and `dispatchId` from the worker-start receipt.
- Worker sends exactly one terminal `worker_done` outcome (`succeeded` or `failed`) for its active dispatch, even when it fails.
- Include summary, files modified, tests, remaining work and both IDs.
- Use `ask`/escalation for blocking decisions instead of waiting for local interactive input that the coordinator cannot see.
- A retry is a new dispatch attempt linked to the prior dispatch; do not let late messages from stale attempts close the new attempt.

The currently documented command family includes `check`, `send`, `worker-show`, `worker-read`, `worker-stop`, `worker-release`, `task-list`, `task-update`, `gate-create` and `gate-resolve`. Consult the installed skill for exact options and semantics.

## 4. Coordinator loop

1. Create a run and persist its run ID.
2. Create tasks with dependencies and clear task specs.
3. Dispatch only tasks whose dependencies are satisfied and whose write scopes do not overlap.
4. Poll/check messages; process all messages in a delivery before acknowledging it, according to the runtime’s delivery semantics.
5. On `worker_done`, validate task/dispatch ID, collect report, review and QA.
6. Update external state store; do not rely only on Orca terminal history.
7. Retry only after failure analysis and within retry budget.
8. Stop/close or release completed worker sessions according to the receipt and installed docs.

## 5. Recovery and cleanup

- Inspect current task/dispatch state before starting a retry.
- Never reset orchestration state while another coordinator/run is active.
- Avoid broad terminal-close commands when a worker release/recovery receipt is pending or unknown.
- Keep Git worktree changes safe before stopping a Worker.
- Do not delete worktrees or branches until their commits/uncommitted changes are reconciled.

## 6. Fallback mode

If Orca orchestration is not enabled or available:
- Use `git worktree` manually, one per code-writing Worker.
- Use task/worker templates and persistent state.
- Manually record owner, branch, dispatch attempt, status and completion report.
- Keep concurrency at one or two until a reliable supervisor is available.

## 7. Official documentation

https://orca.dev/docs/cli/orchestration
