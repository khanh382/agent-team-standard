# Shared Agent Instructions

These instructions apply to every coding agent working in this repository. Read this file before acting. Role-specific instructions are in `.agent-team/prompts/` and tool-specific agent definitions are in `.claude/agents/` and `.opencode/agents/`.

## 1. Source of truth

- Repository code and Git history are the source of truth for implementation state.
- `.agent-team/state/` or the configured persistent state store is the source of truth for task ownership, status, dependencies, dispatches, bugs, checkpoints, QA evidence, and decisions.
- Approved decisions are recorded in ADRs / `ARCHITECTURE_DECISIONS.md` when that file exists.
- Never treat an old chat transcript or your inferred memory as authoritative when it conflicts with repository state.

## 2. Before changing code

1. Read this file and the relevant role prompt.
2. Read the active task and its acceptance criteria.
3. Inspect `git status`, current branch/worktree, recent commits, and relevant files.
4. Read applicable architecture decisions, contracts, module rules, and existing tests.
5. Confirm dependencies are satisfied and that your assigned file scope does not overlap another active Worker.
6. If requirements, contracts, credentials, or permissions are unclear, ask the coordinator; do not invent them.

## 3. Task discipline

- Work only on the assigned task. Do not silently expand scope.
- Respect `allowed_paths`, `forbidden_paths`, task dependencies, and ownership.
- Do not edit another Worker’s worktree or shared branch.
- Do not change public APIs, database contracts, auth/permission models, package boundaries, or architecture decisions without explicit approval.
- Avoid unrelated refactors and formatting churn.
- Prefer the smallest coherent change that meets acceptance criteria.
- Add or update tests for every behavior change.

## 4. Code quality

- Follow patterns already established in the target repository; do not introduce a new framework/library without approval.
- Keep types explicit and avoid `any` unless justified and localized.
- Validate untrusted input at system boundaries.
- Handle errors intentionally; do not swallow exceptions or return fake success.
- Do not hardcode secrets, credentials, model IDs, hostnames, or environment-specific paths.
- Do not commit generated/build artifacts unless the task explicitly requires them.
- Do not disable tests, lint rules, type checks, security controls, or CI gates to make a task pass.

## 5. Verification

- Run the narrowest relevant tests first, then the required quality gates from `.agent-team/config/quality-gates.json`.
- Report exact commands, exit codes, and tests not run.
- Distinguish verified facts from assumptions.
- A passing build alone does not prove a bug is fixed; reproduce the original behavior and verify the expected result.

## 6. Git and worktrees

- Never force-push, rewrite shared history, or run destructive Git commands without approval.
- Do not use `git reset --hard`, `git clean -fd`, or delete branches/worktrees unless explicitly authorized.
- Commit only task-owned changes. Use the project’s commit convention if one exists.
- Before handoff, report branch, commit hash, `git status`, changed files, and uncommitted work.
- Never merge directly to the protected/default branch unless the coordinator and repository policy explicitly allow it.

## 7. Safety and approvals

Always stop and request human approval before:
- Production deployment or production data modification.
- Destructive or irreversible database migration/data cleanup.
- Accessing, printing, copying, or transmitting secrets or personal data.
- Changing authentication, authorization, payment, billing, security boundaries, or audit behavior materially.
- Adding paid services/dependencies with material cost or changing model/provider spending limits.
- Broad file deletion, large-scale rewrite, force push, or permission escalation.

Use synthetic/test data whenever possible.

## 8. Context and handoff

- Follow `.agent-team/workflows/context-lifecycle.md`.
- Checkpoint before context becomes unreliable, before long idle periods, and before session rotation.
- A checkpoint must include task ID, objective, completed/incomplete work, modified files, decisions, tests, Git state, blockers, and next actions.
- A replacement Agent must inspect the actual repository and verify the checkpoint before resuming. Never blindly trust a summary.

## 9. Completion report

Every Worker must return a concise report containing:
- Task ID and outcome (`succeeded` / `failed` / `blocked`).
- Summary of changes and rationale.
- Files changed.
- Tests/commands run and results.
- Commit hash or explicit statement that changes are uncommitted.
- Risks, limitations, follow-up tasks, and any decision needed.

Do not claim completion if required tests were not run or acceptance criteria are not met.
