# Worker Lifecycle and Dispatch Contract

## Before dispatch

Leader verifies: task exists; dependencies satisfied; one owner selected; paths disjoint; contract frozen; acceptance criteria testable; model/provider available; worktree strategy selected; risk and approvals assessed.

## Worker start brief

Provide task ID, dispatch ID (if available), objective, context links, allowed paths, forbidden paths, dependencies, expected output, acceptance criteria, tests, retry ceiling, escalation path and checkpoint requirement.

## While running

Worker reports progress at milestones or requested heartbeat interval. A heartbeat is not task completion. If blocked, Worker sends a question/escalation with options and impact; it must not make up an answer to unblock itself.

## Completion contract

Worker sends one terminal result for the active dispatch:
- `succeeded`: acceptance criteria implemented, evidence supplied, code/commit state explicit.
- `failed`: work attempted but failed; include diagnostics and safe state.
- `blocked`: cannot proceed safely; include missing decision/permission/dependency.

For Orca supervised dispatches, include both task ID and dispatch ID in completion/heartbeat messages as required by the installed runtime.

## Stale dispatch protection

A retry is a new dispatch attempt linked to the previous dispatch. The coordinator must reject late completion from stale attempts and verify that only one active writer owns the task’s worktree.

## Release worker resources

After accepted completion, archive/release the Worker according to the runtime. Retain a worker only for active debugging or explicit owner request. Do not keep completed terminals open solely as a history store; use persistent records and runtime history.
