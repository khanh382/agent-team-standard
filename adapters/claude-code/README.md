# Claude Code Adapter

Root `CLAUDE.md` is intentionally short and points to `AGENTS.md` and the detailed `.agent-team/` documents. Project subagents are under `.claude/agents/`.

Use the main Claude Code session as the Technical Leader by default. Delegate bounded analysis/review/QA-support tasks to subagents when useful, but keep task state and Worker dispatches in the external state store/Orca rather than only in the main conversation.

Do not assume a subagent automatically shares or preserves the parent session's entire context. Give each subagent a focused brief and references to source-of-truth documents. Confirm frontmatter/tool support against the installed Claude Code version.

Official docs: https://docs.anthropic.com/en/docs/claude-code/sub-agents
