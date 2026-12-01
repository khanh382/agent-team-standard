# Bug Fix Orchestration Workflow

## 1. Intake

Capture: title, environment/build, route/page/API, user role, exact steps, expected, actual, frequency, timestamp/timezone, attachments, console/network/server logs and whether the issue is reproducible. Redact credentials and personal data.

## 2. Deduplicate and classify

- Search active/resolved bugs for same symptom, route, stack trace or regression window.
- Link duplicates rather than creating parallel fixes.
- Severity: **S0** critical outage/security/data loss; **S1** core workflow blocked or widespread impact; **S2** important degraded function with workaround; **S3** minor UI/content/low-impact issue.
- Priority is an execution order and may differ from severity; record both when needed.

## 3. Reproduce and analyze

- Reproduce on a safe environment with deterministic test data where possible.
- Collect browser console, network response, server logs, request correlation ID, stack trace and recent commit window.
- Trace the flow across UI → API → service/domain → database/queue/external provider as relevant.
- Report observations separately from root-cause hypotheses and confidence.
- If it cannot be reproduced, do not pretend it was. Create an investigation task or request missing evidence.

## 4. Create fix task

Required fields:
- Linked bug ID and a single accountable owner.
- Root-cause hypothesis with evidence.
- Allowed and forbidden paths.
- Dependencies and shared contract impact.
- Acceptance criteria that directly test the original failure.
- Targeted tests plus regression cases.
- Retry budget and risk classification.

## 5. Execute safely

- Use isolated worktree per Worker.
- Do not dispatch parallel writers to overlapping files.
- Shared API/database changes require contract coordination.
- For a high-risk fix, get human approval before destructive data operations or security boundary changes.

## 6. Review

Reviewer must check the diff, root cause alignment, failure paths, side effects, tests, contract compatibility and regression risk. Reviewer is not the author of the fix and does not edit the code in this review pass.

## 7. QA verification

Minimum for a reproducible bug:
1. Run the original reproduction steps on the patched build.
2. Confirm expected outcome.
3. Run targeted automated test that prevents recurrence where feasible.
4. Run related regression tests and relevant quality gates.
5. Record environment, command/test case, result and artifacts.

## 8. State transitions

`REPORTED → DEDUPLICATING → ANALYZING → READY → IN_PROGRESS → REVIEW → VERIFYING → RESOLVED`

Failure paths:
- Review findings → `IN_PROGRESS` with findings linked to the same task/attempt.
- QA failure → `REOPENED` or `IN_PROGRESS` with reproducible evidence.
- Missing credential/approval/requirement → `BLOCKED`.
- Retry budget exhausted → `BLOCKED` + escalation to Leader/Owner.
- `WONT_FIX` requires reason and owner decision where impact is material.

## 9. Closure rule

A bug is resolved only if the original scenario passes, required regression checks pass, Reviewer has no blocking finding, and QA evidence is recorded. A code commit or Worker message alone is insufficient.
