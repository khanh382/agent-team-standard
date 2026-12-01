# Concurrency and Parallel Work Policy

## Defaults

- Start at **2 concurrent code-writing Workers**.
- Hard default cap: **4 Workers** until the team has measured quality, context and cost.
- Do not maximize concurrency for its own sake. The bottleneck may be integration, review, test environment or shared contracts.

## Conditions for parallel execution

All must be true:
1. Dependencies are satisfied.
2. Shared contracts are frozen or explicit mocks/stubs are agreed.
3. Each task has one owner.
4. Write scopes do not overlap (including shared config, generated files and migration directories).
5. Each Worker has a separate worktree/branch.
6. Integration and QA capacity exists.

## When to serialize

- Multiple tasks change the same API/DTO/schema/shared component.
- A migration changes assumptions used by other tasks.
- One task’s output determines another’s design.
- Integration conflicts or flaky shared environment make concurrency unsafe.

## Increase worker count only after measuring

Track: task completion time, review rejection rate, conflict rate, rework, test failures, context rotations, token/cost spend, and time waiting for QA. If rework/conflicts increase, reduce concurrency.

## Leader’s responsibility

The Leader owns the dependency DAG, file ownership map, dispatch slots, and pause/resume decisions. Workers do not self-assign overlapping work.
