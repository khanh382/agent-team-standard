# Operating Model — End-to-End Agent Team

## A. Intake and understand

1. Leader receives goal, bug, or change request.
2. Read shared rules and inspect the real repository. Do not assume a stack or folder layout that is not present.
3. Normalize the request into objective, scope, expected behavior, constraints, risk and acceptance criteria.
4. Identify unknowns; ask the owner only for information that materially blocks safe progress.

## B. Plan and freeze contracts

1. Map modules, dependencies, existing code and quality commands.
2. Record proposed architecture decisions as ADRs; mark approval-required decisions.
3. Freeze shared interfaces (API, database, event, shared types) before parallel implementation.
4. Build a task DAG. Each task must have a single owner, bounded scope, allowed/forbidden paths, dependencies and test criteria.
5. Split tasks by independent module/vertical slice. Do not parallelize merely to increase Worker count.

## C. Dispatch

1. Start with at most two concurrent Workers.
2. Create an isolated child worktree/branch for each code-writing Worker.
3. Send a compact task brief plus references to source-of-truth docs.
4. Record task ID, dispatch ID, Worker runtime, effective model, branch/worktree and start time.
5. Require Worker heartbeat/status according to orchestration runtime capability.

## D. Implement and report

1. Worker reads `AGENTS.md`, task and local conventions.
2. Worker changes only its allowed scope.
3. Worker runs targeted tests and reports exact evidence.
4. Worker commits only task-owned changes if the workflow requires commits; otherwise reports uncommitted state explicitly.
5. Worker sends exactly one final completion/failure outcome for its active dispatch when the runtime requires it.

## E. Review and QA

1. Reviewer inspects diff independently and returns findings with evidence.
2. Blocking findings return to the same task with a new attempt; do not silently create a conflicting task.
3. QA validates acceptance criteria and required quality gates.
4. Failed QA reopens the task/bug with reproduction and failure evidence.

## F. Integrate and learn

1. Leader verifies dependencies and integration conflicts.
2. Merge only according to repository policy and after required gates pass.
3. Update task state, architecture docs, API/database docs, checkpoints and audit trail.
4. Run broader integration/regression tests when a batch is integrated.
5. Keep unresolved items explicit; do not mark the overall objective complete while critical tasks remain blocked.

## G. Completion and release

1. Confirm all acceptance criteria are met and QA evidence is attached.
2. Summarize changed modules, commits, test results, known limitations and unresolved risks.
3. Request human approval for protected actions and final acceptance.
4. Release only after the release checklist and approval gates are satisfied.
