# Git and Worktree Policy

- One code-writing Worker per worktree/branch; default one task per worktree.
- Keep a clean base branch and record its commit before creating worktrees.
- Give each Worker an explicit path scope; use separate worktrees even if paths appear disjoint when practical.
- Do not share mutable working directories between Agents.
- Do not let two Agents commit/push the same branch concurrently.
- Before integration, inspect diff, untracked files, tests and commit ancestry.
- Rebase/merge only under the repository’s agreed integration policy; do not rewrite shared history or force-push without approval.
- Never run destructive cleanup (`reset --hard`, `clean -fd`, deleting worktrees/branches) without explicit authorization and verified backups.
- A checkpoint records branch, worktree, commit, `git status`, staged/unstaged/untracked changes and safe resume point.
