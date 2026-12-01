# Control Plane Blueprint — Optional Next Implementation Layer

This starter documents the architecture; a persistent always-on scheduler is a separate implementation. Recommended service boundaries if/when building it:

1. **API / Intake** — accepts tasks, bugs, attachments metadata and owner decisions.
2. **State Store** — PostgreSQL is authoritative for runs, tasks, dependencies, dispatches, sessions, checkpoints, bugs, QA and audit.
3. **Scheduler** — claims only ready tasks using transactional locking; checks concurrency, dependencies, path ownership and approval gates.
4. **Runtime Adapters** — Orca/Claude Code/OpenCode adapters start workers, deliver task briefs and normalize messages.
5. **Event Processor** — idempotently processes worker status/completion, retries and QA results; rejects stale dispatch IDs.
6. **Context Manager** — consumes trustworthy runtime usage telemetry where available, requests checkpoints and proposes safe session rotation.
7. **Quality Gate Service** — executes project-defined checks in isolated environments and stores artifacts/results.
8. **Notification / Approval** — asks the human owner for protected decisions and releases.

## Critical implementation requirements

- Use transactional task claiming or a queue with visibility timeout/lease to prevent two coordinators from claiming the same task.
- Use idempotency keys for event ingestion and dispatch completion.
- Tie every completion, heartbeat and checkpoint to task ID + dispatch ID + session ID.
- A worker lease expires only after heartbeat timeout and recovery checks; do not start a second writer while the first may still be active.
- Persist event/audit history append-only where possible.
- Store secrets in a dedicated secret manager or protected environment, never in task JSON or prompts.
- Keep scheduler decisions deterministic and observable. The model proposes plans; the control plane enforces policy.
- Bound retries, concurrency, token/cost budgets and maximum execution time.
- Provide a kill/pause switch that stops new dispatches without deleting active work.
- Separate staging and production credentials; require explicit approval for production actions.

## Recommended state lifecycle

`intake → analyzed → planned → ready → leased → dispatched → executing → review → qa → completed`

Failure/side states: `blocked`, `retry_wait`, `failed`, `cancelled`, `reopened`, `approval_pending`.

A model response must never directly mutate protected state without validation by the control plane.
