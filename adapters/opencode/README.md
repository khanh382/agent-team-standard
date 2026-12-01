# OpenCode Adapter

Project subagents are defined under `.opencode/agents/*.md`. The files in this directory use the documented Markdown frontmatter style with `description` and `mode: subagent`; model IDs are intentionally omitted so this starter does not force an unverified provider/model.

Before dispatch:
1. Confirm OpenCode sees the project directory and custom agents.
2. Connect/configure the desired provider using the installed OpenCode flow.
3. Discover available models using the installed version (`/models` in the interactive UI is one common route; check current CLI docs for non-interactive use).
4. Set the effective model at the supported configuration/dispatch layer.
5. Confirm the Reviewer uses a model/provider independent from the Coder when possible.

Reviewer is configured to deny edits. It may still need repository-read tools or shell inspection depending on your local permissions. Do not grant write permissions merely to make review convenient.

Official docs: https://opencode.ai/docs/agents
