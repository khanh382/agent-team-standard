# Runtime Adapters

The starter separates reusable role/workflow definitions from runtime-specific integration.

- `orca/` — supervised runs, tasks, dispatches, messages and worktrees.
- `opencode/` — project subagent files and model setup notes.
- `claude-code/` — short root instructions and project subagents.

An adapter is considered active only after a live smoke test confirms that it can start the expected runtime, read the task brief, access the right worktree, report completion and preserve the task/dispatch identity. File presence alone does not prove integration works.
