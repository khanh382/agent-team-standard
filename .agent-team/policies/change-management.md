# Change Management and Architecture Guard

Changes are classified:

- **Local implementation**: within task scope and approved design; Worker may proceed.
- **Cross-module change**: affects multiple modules/contracts; notify Leader and identify consumers/tests.
- **Protected change**: architecture, auth/security, public API, database strategy, deployment, secrets, production data; require decision record and human approval where configured.

Before a protected change:
1. Explain current behavior and why change is needed.
2. List options and trade-offs.
3. Identify affected modules, consumers, migrations and compatibility risks.
4. Define test, rollout and rollback/recovery plan.
5. Record decision and approver.

Architecture Guard is not only a prompt instruction. Enforce where possible with CODEOWNERS, branch protection, lint rules, contract tests, migration review, CI and permission boundaries.
