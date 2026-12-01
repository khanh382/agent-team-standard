#!/usr/bin/env python3
"""Small standard-library CLI for Agent Team starter metadata."""
from __future__ import annotations
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".agent-team"
STATE = BASE / "state"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def next_id(kind: str, directory: Path) -> str:
    date = datetime.now(timezone.utc).strftime("%Y%m%d")
    prefix = f"{kind}-{date}-"
    numbers = []
    if directory.exists():
        for p in directory.glob(f"{prefix}*.json"):
            m = re.search(r"-(\d+)$", p.stem)
            if m:
                numbers.append(int(m.group(1)))
    return prefix + f"{max(numbers, default=0)+1:03d}"


def slug(text: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9._-]+", "-", text.strip().lower()).strip("-._")
    return value[:70] or "item"


def cmd_validate(_: argparse.Namespace) -> int:
    required = [
        ROOT / "AGENTS.md", ROOT / "CLAUDE.md",
        BASE / "config/team.json", BASE / "config/context-policy.json",
        BASE / "config/quality-gates.json", BASE / "config/retry-policy.json",
        BASE / "config/architecture-policy.json", BASE / "config/routing.json",
        BASE / "schemas/task.schema.json", BASE / "schemas/bug.schema.json",
        BASE / "schemas/checkpoint.schema.json", BASE / "storage/postgres-schema.sql",
        ROOT / ".opencode/agents/reviewer.md", ROOT / ".claude/agents/bug-manager.md",
    ]
    missing = [str(p.relative_to(ROOT)) for p in required if not p.exists()]
    json_files = sorted(BASE.rglob("*.json")) + sorted(BASE.rglob("*.schema.json"))
    errors = []
    for p in json_files:
        try:
            load_json(p)
        except Exception as exc:
            errors.append(f"{p.relative_to(ROOT)}: {exc}")
    try:
        team = load_json(BASE / "config/team.json")
        if int(team["concurrency"]["initial_max_workers"]) > int(team["concurrency"]["hard_max_workers"]):
            errors.append("initial_max_workers must not exceed hard_max_workers")
        ctx = load_json(BASE / "config/context-policy.json")["thresholds_percent"]
        ordered = [ctx[k] for k in ("monitor", "checkpoint", "prepare_rotation", "emergency")]
        if ordered != sorted(ordered) or any(not 0 < x <= 100 for x in ordered):
            errors.append("context thresholds must be increasing and between 1 and 100")
    except Exception as exc:
        errors.append(f"config consistency: {exc}")
    if missing or errors:
        print("VALIDATION: FAILED")
        for item in missing:
            print(f"MISSING: {item}")
        for item in errors:
            print(f"ERROR: {item}")
        return 1
    print(f"VALIDATION: PASS ({len(json_files)} JSON files parsed; required files present)")
    print("Note: This validates starter structure/config syntax, not Orca/provider runtime connectivity.")
    return 0


def cmd_new_task(args: argparse.Namespace) -> int:
    folder = STATE / "tasks"
    task_id = next_id("TASK", folder)
    stamp = now_iso()
    record = {
        "task_id": task_id, "title": args.title, "task_type": args.type,
        "status": "pending", "priority": args.priority, "module": args.module,
        "owner_role": args.owner, "assigned_agent": None,
        "description": args.description or args.title, "dependencies": [],
        "allowed_paths": [], "forbidden_paths": [],
        "acceptance_criteria": ["Define and verify the expected behavior before implementation."],
        "required_tests": ["targeted", "review", "relevant_regression"],
        "retry_count": 0, "max_retries": 3,
        "created_at": stamp, "updated_at": stamp, "decision_required": False
    }
    write_json(folder / f"{task_id}.json", record)
    md = f"# {task_id} — {args.title}\n\n- Type: {args.type}\n- Priority: {args.priority}\n- Status: pending\n- Module: {args.module}\n- Owner role: {args.owner}\n- Created: {stamp}\n\n## Objective\n{record['description']}\n\n## Allowed paths\n- Define before dispatch.\n\n## Forbidden paths\n- Define before dispatch.\n\n## Acceptance criteria\n- [ ] Replace starter criterion with project-specific measurable criteria.\n\n## Required tests\n- [ ] Targeted\n- [ ] Review\n- [ ] Regression\n\n## Worker report\n- Outcome:\n- Changed files:\n- Commit:\n- Tests:\n- Blockers:\n"
    (folder / f"{task_id}.md").write_text(md, encoding="utf-8")
    print(task_id)
    print(folder / f"{task_id}.json")
    return 0


def cmd_new_bug(args: argparse.Namespace) -> int:
    folder = STATE / "bugs"
    bug_id = next_id("BUG", folder)
    stamp = now_iso()
    record = {
        "bug_id": bug_id, "title": args.title, "severity": args.severity,
        "status": "reported", "module": args.module, "environment": {},
        "steps_to_reproduce": [], "expected": args.expected, "actual": args.actual,
        "attachments": [], "suspected_root_cause": None, "linked_tasks": [],
        "retry_count": 0, "created_at": stamp, "updated_at": stamp
    }
    write_json(folder / f"{bug_id}.json", record)
    md = f"# {bug_id} — {args.title}\n\n- Severity: {args.severity}\n- Status: reported\n- Module: {args.module}\n- Created: {stamp}\n\n## Steps to reproduce\n1. Add exact steps.\n\n## Expected\n{args.expected}\n\n## Actual\n{args.actual}\n\n## Evidence\n- Attachments/logs (redact secrets):\n\n## Investigation\n- Observed facts:\n- Root-cause hypothesis:\n- Linked task:\n\n## Verification\n- Original reproduction result:\n- Regression results:\n- QA evidence:\n"
    (folder / f"{bug_id}.md").write_text(md, encoding="utf-8")
    print(bug_id)
    print(folder / f"{bug_id}.json")
    return 0


def cmd_context_check(args: argparse.Namespace) -> int:
    policy = load_json(BASE / "config/context-policy.json")
    thresholds = policy["thresholds_percent"]
    pct = (args.used / args.total) * 100 if args.total > 0 else 0
    if pct >= thresholds["emergency"]:
        level, action = "EMERGENCY", policy["actions"]["emergency"]
    elif pct >= thresholds["prepare_rotation"]:
        level, action = "PREPARE_ROTATION", policy["actions"]["prepare_rotation"]
    elif pct >= thresholds["checkpoint"]:
        level, action = "CHECKPOINT", policy["actions"]["checkpoint"]
    elif pct >= thresholds["monitor"]:
        level, action = "MONITOR", policy["actions"]["monitor"]
    else:
        level, action = "NORMAL", "Continue normally; keep persistent task state current."
    out = {"agent": args.agent, "used": args.used, "total": args.total, "usage_percent": round(pct, 2), "level": level, "action": action}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_checkpoint(args: argparse.Namespace) -> int:
    folder = STATE / "checkpoints"
    stamp = now_iso()
    safe_agent = slug(args.agent)
    checkpoint_id = f"CHK-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{safe_agent}"
    record = {
        "checkpoint_id": checkpoint_id, "agent": args.agent, "created_at": stamp,
        "context_usage_percent": args.context_percent, "objective": args.summary,
        "task_id": args.task_id, "completed_work": [], "incomplete_work": [args.next_step] if args.next_step else [],
        "modified_files": [], "decisions": [], "git_state": {"must_be_filled": True},
        "tests": [], "blockers": [], "next_actions": [args.next_step] if args.next_step else [],
        "handoff_verified": False
    }
    path = folder / f"{checkpoint_id}.json"
    write_json(path, record)
    md = f"# Checkpoint — {checkpoint_id}\n\n- Agent: {args.agent}\n- Task ID: {args.task_id or 'not set'}\n- Created: {stamp}\n- Context usage: {args.context_percent if args.context_percent is not None else 'unknown'}\n\n## Objective / summary\n{args.summary}\n\n## Completed work\n- Fill in.\n\n## Incomplete work\n- {args.next_step or 'Fill in.'}\n\n## Modified files\n- Fill in.\n\n## Decisions and constraints\n- Fill in.\n\n## Tests and evidence\n- Fill in exact commands and results.\n\n## Git state\n- Worktree:\n- Branch:\n- HEAD:\n- git status:\n- Uncommitted work:\n\n## Blockers / risks\n- Fill in.\n\n## Next actions\n1. {args.next_step or 'Fill in.'}\n\n## Safe resume point\n- Fill in.\n"
    (folder / f"{checkpoint_id}.md").write_text(md, encoding="utf-8")
    print(path)
    print("Complete the Markdown checkpoint with real Git/test state before session rotation.")
    return 0


def cmd_board(_: argparse.Namespace) -> int:
    for label, folder in (("TASKS", STATE / "tasks"), ("BUGS", STATE / "bugs")):
        print(f"\n{label}")
        found = False
        for p in sorted(folder.glob("*.json")) if folder.exists() else []:
            try:
                item = load_json(p)
            except Exception as exc:
                print(f"  INVALID {p.name}: {exc}")
                continue
            found = True
            key = "task_id" if label == "TASKS" else "bug_id"
            print(f"  {item.get(key)} | {item.get('status')} | {item.get('title')}")
        if not found:
            print("  (empty)")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Agent Team starter helper")
    sub = p.add_subparsers(dest="command", required=True)
    v = sub.add_parser("validate", help="Validate starter files and JSON syntax")
    v.set_defaults(func=cmd_validate)
    t = sub.add_parser("new-task", help="Create task metadata and Markdown record")
    t.add_argument("--title", required=True)
    t.add_argument("--type", choices=["feature","bug","chore","research","refactor","documentation"], default="feature")
    t.add_argument("--priority", choices=["critical","high","medium","low"], default="medium")
    t.add_argument("--module", default="unassigned")
    t.add_argument("--owner", default="unassigned")
    t.add_argument("--description", default="")
    t.set_defaults(func=cmd_new_task)
    b = sub.add_parser("new-bug", help="Create bug metadata and report")
    b.add_argument("--title", required=True)
    b.add_argument("--severity", choices=["S0","S1","S2","S3"], default="S2")
    b.add_argument("--module", default="unassigned")
    b.add_argument("--expected", required=True)
    b.add_argument("--actual", required=True)
    b.set_defaults(func=cmd_new_bug)
    c = sub.add_parser("context-check", help="Evaluate reported context usage against policy")
    c.add_argument("--agent", required=True)
    c.add_argument("--used", type=int, required=True)
    c.add_argument("--total", type=int, required=True)
    c.set_defaults(func=cmd_context_check)
    h = sub.add_parser("checkpoint", help="Create a checkpoint starter (must be completed before handoff)")
    h.add_argument("--agent", required=True)
    h.add_argument("--task-id", default=None)
    h.add_argument("--summary", required=True)
    h.add_argument("--next-step", default="")
    h.add_argument("--context-percent", type=float, default=None)
    h.set_defaults(func=cmd_checkpoint)
    board = sub.add_parser("board", help="List local file-based tasks and bugs")
    board.set_defaults(func=cmd_board)
    return p


if __name__ == "__main__":
    args = parser().parse_args()
    try:
        sys.exit(args.func(args))
    except KeyboardInterrupt:
        print("Interrupted", file=sys.stderr)
        sys.exit(130)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
