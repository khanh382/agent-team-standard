# Agent Team State Directory

This directory is for small local metadata, not source code or secrets.

- `tasks/` — task JSON + Markdown records.
- `bugs/` — bug JSON + Markdown reports.
- `checkpoints/` — context checkpoints and handoffs.
- `runs/` — run summaries and orchestration receipts.
- `reports/` — Worker, Reviewer and QA reports.
- `decisions/` — local ADR copies if the repository has no central docs/ADR directory.

For a multi-worker or long-running setup, PostgreSQL should be the durable source of state. See `../storage/postgres-schema.sql`. File mode is a bootstrap/convenience path and does not provide safe concurrent writes by multiple processes. Avoid having multiple agents edit the same state file simultaneously.

Do not store secrets, credentials, customer personal data or production dumps here.
