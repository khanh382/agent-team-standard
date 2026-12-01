# Context Lifecycle — Monitor, Checkpoint, Compact, Rotate, Recover

## 1. Scope

Manage context per Agent/session, not as one team-wide percentage. A Leader and each Worker have separate context budgets and different recovery needs.

## 2. Measurement

- Prefer actual context/token usage from the runtime/provider when exposed.
- Record model name, context capacity, usage timestamp and measurement source.
- If exact telemetry is unavailable, use conservative step-count/task-complexity checkpoints. Do not invent a percentage.
- Thresholds in `config/context-policy.json` are defaults and must be tuned to the actual model/runtime.

## 3. Actions by threshold

- **60% monitor**: refresh task status, avoid unrelated file dumps, summarize new decisions into persistent records.
- **75% checkpoint**: write full checkpoint; sync task/dispatch state, decisions, files, test evidence and next actions.
- **85% prepare rotation**: stop accepting new tasks; finish safe atomic action; checkpoint; hand off at a safe point.
- **90% emergency**: prioritize saving recoverable state; no new scope or risky commands; escalate if active operation cannot be safely paused.

## 4. Compaction versus rotation

- Use native compaction/summarization only if supported and if it preserves the required context.
- Compaction is not a substitute for durable checkpointing.
- Rotate to a new session when the context is still at risk, quality degrades, or a clean task boundary is reached.
- Do not rotate while a file write, migration, deployment, non-idempotent command or tool call is active.

## 5. Required checkpoint

Include:
- Agent/session identity, task ID, dispatch ID, timestamp and context measurement/source.
- Objective, task scope, current status and owner.
- Completed and incomplete work.
- Modified/untracked files and relevant diff summary.
- Branch, worktree, last commit and `git status`.
- Decisions made and links to ADR/contracts.
- Commands/tests run, exact results and tests not run.
- Known issues, blockers, assumptions and risks.
- Ordered next actions and safe resume point.

Use `.agent-team/templates/checkpoint.md` and schema `schemas/checkpoint.schema.json`.

## 6. Rotation procedure

1. Pause new task dispatch to the Agent.
2. Wait for active tool calls to finish or reach a safe stop.
3. Save files and inspect `git status` / `git diff`.
4. Write checkpoint and update persistent task/dispatch state.
5. Ensure uncommitted work is preserved in the same worktree; do not move another Agent’s branch.
6. Stop/archive old session according to runtime procedure.
7. Start successor with task ID, checkpoint path and minimum source-of-truth references.
8. Successor runs the recovery checklist before editing.
9. Leader records the handoff and confirms the previous dispatch cannot still write concurrently.

## 7. Recovery verification

The successor must inspect actual repository state, task owner, active dispatch, Git diff, changed files, relevant ADRs/contracts and test evidence. If checkpoint and repository disagree, stop and reconcile; never reset/overwrite uncertain work.

## 8. Preventive context hygiene

- Keep root instructions concise; load detailed role/workflow documents on demand.
- Delegate bounded research/coding tasks to subagents with a clear output contract.
- Return concise findings with paths and line references rather than entire files.
- Do not repeatedly paste full logs; store artifacts and summarize relevant excerpts.
- Keep project memory curated: decisions and invariants, not a diary of every tool call.
- Update persistent state after each meaningful milestone, not only at context threshold.
