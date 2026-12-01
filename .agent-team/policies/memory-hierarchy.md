# Persistent Memory Hierarchy

Use the smallest authoritative source for each fact:

1. **Current code + Git** — actual implementation, current branch, diffs and commits.
2. **Approved ADR / contracts** — approved architecture and interface decisions.
3. **Persistent task/bug/dispatch state** — ownership, status, dependencies, retries, blockers and evidence.
4. **Checkpoint / handoff** — current Agent’s resumable work state.
5. **Root instructions** — stable repository-wide invariants and workflow entry points.
6. **Conversation context** — temporary interaction only; never the sole source of truth.

Do not duplicate the entire project spec in every prompt. Store stable information once and link to it. If sources conflict, stop and reconcile based on recency, approval status and actual code; do not silently choose.
