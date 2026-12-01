# Release and Production Safety Workflow

## Pre-release

- Confirm approved scope, target commit, environment, config and feature flags.
- Confirm unresolved S0/S1 bugs are zero or explicitly accepted by the owner.
- Confirm review, lint, typecheck, tests, build, E2E and security gates required for this release.
- Review database migrations, data compatibility, backup and rollback/recovery plan.
- Check observability, error reporting, health checks and operational ownership.
- Ensure secrets are provided via approved secret manager/environment, never copied into agent prompts or logs.

## Staging

- Deploy to staging using documented procedure.
- Run smoke tests and critical user journeys.
- Record evidence, issues and go/no-go recommendation.

## Production

- Require explicit human approval.
- Use least-privilege credentials and documented deployment path.
- Monitor health and errors after deployment.
- If rollback criteria are met, follow approved rollback plan and record outcome.

Agents may prepare commands/checklists and explain risks, but must not deploy or modify production data without approval.
