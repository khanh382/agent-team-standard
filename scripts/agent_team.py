#!/usr/bin/env python3
"""Agent Team Standard CLI — the Leader's ledger and helper for the ORCA_MANAGED flow.

Standard library only (Python 3.9+). It never starts agents or merges anything by itself:
it validates plans/profiles, tracks task state with an append-only event log, renders
briefs for Orca workers and PR descriptions, checks readiness (doctor) and installs the
framework into other repositories (init).

Exit codes: 0 OK/READY/WARNING, 1 validation or rule violation, 2 usage error, 3 doctor BLOCKED.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:  # POSIX file locking; Windows falls back to no lock (single Leader assumed).
    import fcntl  # type: ignore
except ImportError:  # pragma: no cover
    fcntl = None  # type: ignore

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
PRIORITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
ACTIVE_STATES = {"IN_PROGRESS", "REVIEW", "CHANGES_REQUESTED", "APPROVED", "PR_OPEN", "MERGE_CONFLICT"}
CODER_BUSY_STATES = {"IN_PROGRESS", "CHANGES_REQUESTED", "MERGE_CONFLICT"}
SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
FINDING_RE = re.compile(r"^\s*-\s*\[(BLOCKER|MAJOR|MINOR|NIT)\]\s*(.+)$", re.IGNORECASE)


class CliError(Exception):
    """User-facing error (exit code 1)."""


# ----------------------------------------------------------------------------- paths & io

class Ctx:
    def __init__(self, root: Path):
        self.root = root
        self.base = root / ".agent-team"
        self.framework_path = self.base / "framework.json"
        self.profile_path = self.base / "project" / "profile.json"
        self.schemas = self.base / "schemas"
        self.templates = self.base / "templates"
        self.state = self.base / "state"
        self.tasks_dir = self.state / "tasks"
        self.events_path = self.state / "events.jsonl"
        self.run_path = self.state / "run.json"
        self.briefs_dir = self.state / "briefs"
        self.reports_dir = self.state / "reports"
        self._framework: Optional[dict] = None
        self._profile: Optional[dict] = None

    @property
    def framework(self) -> dict:
        if self._framework is None:
            self._framework = load_json(self.framework_path)
        return self._framework

    @property
    def profile(self) -> dict:
        if self._profile is None:
            self._profile = load_json(self.profile_path)
        return self._profile

    def app(self, app_id: str) -> dict:
        for app in self.profile.get("apps", []):
            if app.get("id") == app_id:
                return app
        raise CliError(f"app '{app_id}' không có trong profile.json")

    @property
    def integration_branch(self) -> str:
        return self.profile.get("git", {}).get("integration_branch") or self.framework["git_defaults"]["integration_branch"]

    @property
    def remote(self) -> str:
        return self.profile.get("git", {}).get("remote", "origin")


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> Any:
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise CliError(f"không tìm thấy {path}")
    except json.JSONDecodeError as exc:
        raise CliError(f"{path}: JSON không hợp lệ ({exc})")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


class StateLock:
    def __init__(self, ctx: Ctx):
        self.path = ctx.state / ".lock"
        self.fh = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = self.path.open("a+")
        if fcntl:
            fcntl.flock(self.fh.fileno(), fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        if fcntl and self.fh:
            fcntl.flock(self.fh.fileno(), fcntl.LOCK_UN)
        if self.fh:
            self.fh.close()


def emit(data: Any, as_json: bool, text: str) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2) if as_json else text)


def run_cmd(args: List[str], cwd: Optional[Path] = None, timeout: int = 20) -> Tuple[int, str]:
    try:
        out = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return out.returncode, (out.stdout + out.stderr).strip()
    except FileNotFoundError:
        return 127, f"{args[0]}: not found"
    except subprocess.TimeoutExpired:
        return 124, f"{' '.join(args)}: timeout"


def slugify(text: str, limit: int = 40) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return value[:limit].rstrip("-") or "task"


def bullets(items: List[str], empty: str = "- (không có)") -> str:
    return "\n".join(f"- {x}" for x in items) if items else empty


# ----------------------------------------------------------------------------- mini JSON-schema validator

def validate_schema(instance: Any, schema: dict, root: Optional[dict] = None, path: str = "$") -> List[str]:
    """Subset of JSON Schema 2020-12: type, enum, required, properties, items, minItems,
    minLength, minimum, pattern, $ref (#/$defs/...)."""
    root = root or schema
    errs: List[str] = []
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            return [f"{path}: $ref không hỗ trợ {ref}"]
        target: Any = root
        for part in ref[2:].split("/"):
            target = target[part]
        return validate_schema(instance, target, root, path)
    types = schema.get("type")
    if types is not None:
        types = types if isinstance(types, list) else [types]
        checks = {
            "object": lambda v: isinstance(v, dict),
            "array": lambda v: isinstance(v, list),
            "string": lambda v: isinstance(v, str),
            "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
            "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
            "boolean": lambda v: isinstance(v, bool),
            "null": lambda v: v is None,
        }
        if not any(checks[t](instance) for t in types):
            return [f"{path}: phải là {'/'.join(types)}"]
    if "enum" in schema and instance not in schema["enum"]:
        errs.append(f"{path}: giá trị '{instance}' không thuộc {schema['enum']}")
    if isinstance(instance, str):
        if len(instance) < schema.get("minLength", 0):
            errs.append(f"{path}: quá ngắn (tối thiểu {schema['minLength']})")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errs.append(f"{path}: '{instance}' không khớp {schema['pattern']}")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool) and "minimum" in schema:
        if instance < schema["minimum"]:
            errs.append(f"{path}: phải >= {schema['minimum']}")
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errs.append(f"{path}: thiếu '{key}'")
        for key, sub in schema.get("properties", {}).items():
            if key in instance:
                errs.extend(validate_schema(instance[key], sub, root, f"{path}.{key}"))
    if isinstance(instance, list):
        if len(instance) < schema.get("minItems", 0):
            errs.append(f"{path}: cần ít nhất {schema['minItems']} phần tử")
        if "items" in schema:
            for i, item in enumerate(instance):
                errs.extend(validate_schema(item, schema["items"], root, f"{path}[{i}]"))
    return errs


# ----------------------------------------------------------------------------- path helpers

def norm_path(p: str) -> str:
    p = p.strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    parts = [s for s in p.split("/") if s]
    while parts and any(ch in parts[-1] for ch in "*?["):
        parts.pop()
    return "/".join(parts)


def paths_overlap(a: str, b: str) -> bool:
    a, b = norm_path(a), norm_path(b)
    if not a or not b:
        return True
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def path_within(child: str, parent: str) -> bool:
    child, parent = norm_path(child), norm_path(parent)
    return not parent or child == parent or child.startswith(parent + "/")


# ----------------------------------------------------------------------------- task store

def task_file(ctx: Ctx, task_id: str) -> Path:
    return ctx.tasks_dir / f"{task_id}.json"


def load_tasks(ctx: Ctx) -> List[dict]:
    if not ctx.tasks_dir.exists():
        return []
    return [load_json(p) for p in sorted(ctx.tasks_dir.glob("T-*.json"))]


def load_task(ctx: Ctx, task_id: str) -> dict:
    p = task_file(ctx, task_id)
    if not p.exists():
        raise CliError(f"không có task {task_id}")
    return load_json(p)


def save_task(ctx: Ctx, task: dict) -> None:
    task["updated_at"] = now_iso()
    write_json(task_file(ctx, task["task_id"]), task)


def next_task_id(ctx: Ctx) -> str:
    nums = [int(p.stem[2:]) for p in ctx.tasks_dir.glob("T-*.json") if p.stem[2:].isdigit()] if ctx.tasks_dir.exists() else []
    return f"T-{max(nums, default=0) + 1:04d}"


def run_info(ctx: Ctx) -> dict:
    return load_json(ctx.run_path) if ctx.run_path.exists() else {}


def append_event(ctx: Ctx, event_type: str, task_id: Optional[str], data: dict, actor: str = "leader") -> dict:
    run_id = run_info(ctx).get("run_id")
    event = {
        "event_id": uuid.uuid4().hex,
        "ts": now_iso(),
        "type": event_type,
        "actor": actor,
        "run_id": run_id,
        "task_id": task_id,
        "correlation_id": ":".join(x for x in (run_id or "no-run", task_id or "-") if x),
        **data,
    }
    ctx.events_path.parent.mkdir(parents=True, exist_ok=True)
    with ctx.events_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event


def transition(ctx: Ctx, task: dict, to: str, reason: str, evidence: Optional[dict] = None) -> None:
    lifecycle = ctx.framework["task_lifecycle"]
    frm = task["status"]
    allowed = lifecycle["transitions"].get(frm, [])
    if to not in allowed:
        raise CliError(f"{task['task_id']}: không được chuyển {frm} → {to} (hợp lệ: {', '.join(allowed) or 'không có'})")
    task["status"] = to
    task.setdefault("history", []).append({"ts": now_iso(), "from": frm, "to": to, "reason": reason})
    if to == "BLOCKED":
        task["blocked_reason"] = reason
    elif frm == "BLOCKED":
        task["blocked_reason"] = None
    append_event(ctx, "task.transition", task["task_id"], {"from": frm, "to": to, "reason": reason, "evidence": evidence or {}})


def deps_satisfied(ctx: Ctx, task: dict, by_id: Dict[str, dict]) -> Tuple[bool, List[str]]:
    ok_states = set(ctx.framework["task_lifecycle"]["dependency_satisfied_states"])
    missing = [d for d in task.get("depends_on", []) if by_id.get(d, {}).get("status") not in ok_states]
    return not missing, missing


def coder_for(ctx: Ctx, app_id: str, override: Optional[dict] = None, role: str = "coder") -> dict:
    team = ctx.profile.get("team", {})
    if role == "designer":
        base = dict(team.get("roles", {}).get("designer") or team.get("roles", {}).get("coder", {}))
    else:
        base = dict(team.get("roles", {}).get("coder", {}))
        base.update({k: v for k, v in team.get("coder_overrides", {}).get(app_id, {}).items() if v})
    if override:
        base.update({k: v for k, v in override.items() if v})
    return {"agent": base.get("agent", ""), "model": base.get("model", "")}


def role_cfg(ctx: Ctx, role: str) -> dict:
    cfg = ctx.profile.get("team", {}).get("roles", {}).get(role, {})
    return {"agent": cfg.get("agent", ""), "model": cfg.get("model", "")}


def reviewer_for(ctx: Ctx, task: dict) -> dict:
    """Expected reviewer for a task: default reviewer, upgraded by task risk (profile.team.reviewer_by_risk)."""
    base = role_cfg(ctx, "reviewer")
    tier = ctx.profile.get("team", {}).get("reviewer_by_risk", {}).get(task.get("risk") or "medium") or {}
    base.update({k: v for k, v in tier.items() if v})
    return base


def model_family(model: str) -> str:
    """Model family for 'family' independence: provider prefix and version dropped
    ('opencode-go/deepseek-v4-pro' and 'deepseek/deepseek-flash' → 'deepseek')."""
    name = (model or "").strip().lower().rsplit("/", 1)[-1]
    return name.split("-", 1)[0]


def identity_value(mode: str, who: dict) -> str:
    """Value compared by team.reviewer_must_differ_from_coder (model | agent | family | none)."""
    if mode == "family":
        return model_family(who.get("model") or "")
    return who.get(mode) or ""


def limit_value(ctx: Ctx, name: str) -> int:
    """Loop limit: profile.limits override (project-owned) else framework.json limits."""
    override = (ctx.profile.get("limits") or {}).get(name)
    return int(override if override is not None else ctx.framework["limits"][name])


def max_review_rounds(ctx: Ctx, task: dict) -> int:
    return int(task.get("max_review_rounds") or limit_value(ctx, "max_review_rounds"))


def max_conflict_rounds(ctx: Ctx, task: dict) -> int:
    return int(task.get("max_merge_conflict_rounds") or limit_value(ctx, "max_merge_conflict_rounds"))


# ----------------------------------------------------------------------------- validation (framework/profile/plan)

def validate_profile(ctx: Ctx) -> Tuple[List[str], List[str]]:
    errors, warnings = [], []
    profile = ctx.profile
    errors += validate_schema(profile, load_json(ctx.schemas / "profile.schema.json"))
    ids = [a.get("id") for a in profile.get("apps", [])]
    if len(ids) != len(set(ids)):
        errors.append("profile: app id bị trùng")
    for key in profile.get("team", {}).get("coder_overrides", {}):
        if key not in ids:
            errors.append(f"profile: coder_overrides.{key} không khớp app nào")
    if profile.get("project", {}).get("name") in ("", "CHANGE_ME"):
        warnings.append("profile: project.name chưa đặt (CHANGE_ME)")
    required = profile.get("quality_gates", {}).get("required_commands", [])
    for app in profile.get("apps", []):
        empty = [c for c in required if not app.get("commands", {}).get(c)]
        if empty:
            warnings.append(f"profile: app '{app.get('id')}' chưa khai báo lệnh {', '.join(empty)}")
    return errors, warnings


def validate_framework(ctx: Ctx) -> List[str]:
    errors = []
    fw = ctx.framework
    lc = fw.get("task_lifecycle", {})
    states = set(lc.get("transitions", {}))
    for frm, tos in lc.get("transitions", {}).items():
        for to in tos:
            if to not in states:
                errors.append(f"framework: transition {frm} → {to} trỏ tới trạng thái không định nghĩa")
    task_schema = load_json(ctx.schemas / "task.schema.json")
    enum = set(task_schema["properties"]["status"]["enum"])
    if enum != states:
        errors.append(f"framework: trạng thái lệch với task.schema.json ({sorted(enum ^ states)})")
    for name in ("brief-coder.md", "brief-fix.md", "brief-reviewer.md", "brief-conflict.md",
                 "brief-bug-analyzer.md", "pr-body.md", "review-report.md", "worker-report.md"):
        if not (ctx.templates / name).exists():
            errors.append(f"framework: thiếu template {name}")
    for rel in ("AGENTS.md", "CLAUDE.md", ".agent-team/prompts/leader.md", ".agent-team/prompts/coder.md",
                ".agent-team/prompts/reviewer.md", ".agent-team/prompts/designer.md", ".agent-team/hooks/pre-push"):
        if not (ctx.root / rel).exists():
            errors.append(f"framework: thiếu {rel}")
    return errors


def check_plan(ctx: Ctx, plan: dict) -> Tuple[List[str], List[str], List[List[str]]]:
    errors = validate_schema(plan, load_json(ctx.schemas / "plan.schema.json"))
    warnings: List[str] = []
    if errors:
        return errors, warnings, []
    tasks = plan["tasks"]
    keys = [t["key"] for t in tasks]
    dup = {k for k in keys if keys.count(k) > 1}
    if dup:
        errors.append(f"plan: key bị trùng: {', '.join(sorted(dup))}")
    existing_keys = {t["key"] for t in load_tasks(ctx) if t.get("plan_id") == plan["plan_id"]}
    app_ids = {a["id"] for a in ctx.profile.get("apps", [])}
    shared = [s["path"] for s in ctx.profile.get("shared_paths", [])]
    by_key = {t["key"]: t for t in tasks}
    milestones = {m["id"] for m in plan.get("milestones", [])}
    for t in tasks:
        k = t["key"]
        if t["app"] not in app_ids:
            errors.append(f"{k}: app '{t['app']}' không có trong profile ({', '.join(sorted(app_ids))})")
            continue
        app_path = ctx.app(t["app"])["path"]
        for p in t["paths"]:
            if not path_within(p, app_path) and not any(path_within(p, s) for s in shared):
                errors.append(f"{k}: path '{p}' nằm ngoài app '{t['app']}' ({app_path}) và ngoài shared_paths")
        for d in t.get("depends_on", []):
            if d not in by_key and d not in existing_keys:
                errors.append(f"{k}: depends_on '{d}' không tồn tại")
        if t.get("milestone") and milestones and t["milestone"] not in milestones:
            errors.append(f"{k}: milestone '{t['milestone']}' chưa khai báo")
        tiers = ctx.profile.get("team", {}).get("reviewer_by_risk", {})
        if t.get("risk") in ("high", "critical") and not (tiers.get(t["risk"]) or {}).get("model"):
            warnings.append(f"{k}: risk={t['risk']} nhưng profile.team.reviewer_by_risk.{t['risk']} chưa đặt model — sẽ dùng reviewer mặc định")
        if t.get("role") == "designer" and not ctx.profile.get("team", {}).get("roles", {}).get("designer", {}).get("model"):
            warnings.append(f"{k}: role=designer nhưng profile.team.roles.designer chưa đặt model")
        if t.get("type") == "bug" and not t.get("bug"):
            warnings.append(f"{k}: task bug nên có mục 'bug' (steps/expected/actual)")
    # cycle detection + waves (Kahn)
    graph = {k: [d for d in by_key[k].get("depends_on", []) if d in by_key] for k in by_key}
    indeg = {k: len(v) for k, v in graph.items()}
    children: Dict[str, List[str]] = {k: [] for k in graph}
    for k, deps in graph.items():
        for d in deps:
            children[d].append(k)
    order = {k: i for i, k in enumerate(by_key)}
    waves: List[List[str]] = []
    frontier = sorted((k for k, n in indeg.items() if n == 0), key=order.get)
    seen = 0
    while frontier:
        waves.append(frontier)
        seen += len(frontier)
        nxt = []
        for k in frontier:
            for c in children[k]:
                indeg[c] -= 1
                if indeg[c] == 0:
                    nxt.append(c)
        frontier = sorted(nxt, key=order.get)
    if seen != len(graph):
        cyc = sorted(k for k, n in indeg.items() if n > 0)
        errors.append(f"plan: vòng lặp dependency giữa: {', '.join(cyc)}")
        return errors, warnings, []
    # ancestors for overlap detection
    anc: Dict[str, set] = {}
    for wave in waves:
        for k in wave:
            s = set(graph[k])
            for d in graph[k]:
                s |= anc[d]
            anc[k] = s
    ks = list(by_key)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            if a in anc[b] or b in anc[a]:
                continue
            hits = [(pa, pb) for pa in by_key[a]["paths"] for pb in by_key[b]["paths"] if paths_overlap(pa, pb)]
            if hits:
                pa, pb = hits[0]
                warnings.append(f"{a} và {b} có thể chạy song song nhưng chồng path ('{pa}' / '{pb}') — "
                                "thêm depends_on hoặc tách path; `task ready` sẽ không chạy chúng cùng lúc")
    return errors, warnings, waves


# ----------------------------------------------------------------------------- commands: validate / doctor

def cmd_validate(ctx: Ctx, args) -> int:
    errors = validate_framework(ctx)
    perr, warnings = validate_profile(ctx)
    errors += perr
    task_schema = load_json(ctx.schemas / "task.schema.json")
    for t in load_tasks(ctx):
        errors += [f"{t.get('task_id')}: {e}" for e in validate_schema(t, task_schema)]
    result = {"ok": not errors, "errors": errors, "warnings": warnings}
    lines = [f"VALIDATION: {'PASS' if not errors else 'FAILED'}"]
    lines += [f"ERROR: {e}" for e in errors] + [f"WARNING: {w}" for w in warnings]
    emit(result, args.json, "\n".join(lines))
    return 0 if not errors else 1


def cmd_doctor(ctx: Ctx, args) -> int:
    checks: List[dict] = []

    def add(name: str, level: str, detail: str, fix: str = "") -> None:
        checks.append({"check": name, "level": level, "detail": detail, "fix": fix})

    add("python", "READY" if sys.version_info >= (3, 9) else "BLOCKED", sys.version.split()[0])
    code, out = run_cmd(["git", "rev-parse", "--show-toplevel"], cwd=ctx.root)
    is_git = code == 0
    add("git repo", "READY" if is_git else "BLOCKED", out if is_git else "không phải Git repository", "git init")
    try:
        ferr = validate_framework(ctx)
        perr, pwarn = validate_profile(ctx)
        add("framework files", "READY" if not ferr else "BLOCKED", "; ".join(ferr) or "đủ")
        add("project profile", "BLOCKED" if perr else ("WARNING" if pwarn else "READY"),
            "; ".join(perr + pwarn) or "hợp lệ", "sửa .agent-team/project/profile.json")
    except CliError as exc:
        add("framework/profile", "BLOCKED", str(exc))
        pwarn = []
    if is_git:
        code, remote = run_cmd(["git", "remote", "get-url", ctx.remote], cwd=ctx.root)
        add("git remote", "READY" if code == 0 else "WARNING", remote if code == 0 else f"chưa có remote '{ctx.remote}'",
            f"git remote add {ctx.remote} <url>")
        ib = ctx.integration_branch
        code, _ = run_cmd(["git", "rev-parse", "--verify", "--quiet", f"refs/remotes/{ctx.remote}/{ib}"], cwd=ctx.root)
        add(f"branch {ib}", "READY" if code == 0 else "WARNING",
            f"{ctx.remote}/{ib} có" if code == 0 else f"chưa thấy {ctx.remote}/{ib} (đã git fetch?)",
            f"git fetch {ctx.remote}; nếu chưa có: tạo {ib} theo policies/git.md §4")
        code, hp = run_cmd(["git", "config", "--get", "core.hooksPath"], cwd=ctx.root)
        ok = code == 0 and norm_path(hp) == ".agent-team/hooks"
        add("pre-push hook", "READY" if ok else "WARNING", "đã cài (PARTIAL: client-side)" if ok else "chưa cài",
            "python3 scripts/agent_team.py hooks install")
        code, st = run_cmd(["git", "status", "--porcelain"], cwd=ctx.root)
        add("working tree", "READY" if code == 0 and not st else "WARNING",
            "sạch" if not st else f"{len(st.splitlines())} thay đổi chưa commit")
    # runtimes
    if shutil.which("orca") or shutil.which("orca-ide"):
        exe = "orca" if shutil.which("orca") else "orca-ide"
        code, out = run_cmd([exe, "status", "--json"], timeout=20)
        reachable = False
        try:
            reachable = bool(json.loads(out)["result"]["runtime"]["reachable"])
        except Exception:
            pass
        add("orca", "READY" if reachable else "WARNING",
            "runtime reachable" if reachable else "Orca đã cài nhưng runtime chưa chạy",
            "mở Orca Desktop (cần cho giai đoạn thực thi)")
        if reachable and not args.offline:
            code, out = run_cmd([exe, "agent", "installed", "--json"], timeout=20)
            try:
                team = ctx.profile.get("team", {})
            except CliError:
                team = {}
            wanted = {c.get("agent") for c in list(team.get("roles", {}).values()) + list(team.get("coder_overrides", {}).values()) if c.get("agent")}
            missing = [a for a in sorted(wanted) if a not in out] if code == 0 else []
            add("orca agents", "READY" if code == 0 and not missing else "WARNING",
                "đủ" if code == 0 and not missing else (f"thiếu agent: {', '.join(missing)}" if code == 0 else out[:200]))
    else:
        add("orca", "WARNING", "không tìm thấy lệnh orca", "cài Orca và bật Orchestration")
    for tool, why, level in (("opencode", "runtime Coder mặc định", "WARNING"),
                             ("gh", "tạo/merge PR (03-pr-and-merge)", "WARNING"),
                             ("pandoc", "đọc .docx khi Discovery", "WARNING"),
                             ("pdftotext", "đọc .pdf khi Discovery", "WARNING")):
        add(tool, "READY" if shutil.which(tool) else level, "có" if shutil.which(tool) else f"không có — dùng cho {why}")
    if shutil.which("gh") and not args.offline:
        code, out = run_cmd(["gh", "auth", "status"], timeout=20)
        add("gh auth", "READY" if code == 0 else "WARNING", "đã đăng nhập" if code == 0 else "chưa đăng nhập", "gh auth login")
    # team models & independence
    if ctx.profile_path.exists():
        try:
            team = ctx.profile.get("team", {})
            unset = [r for r, c in team.get("roles", {}).items() if not c.get("model")]
            add("models", "WARNING" if unset else "READY",
                f"chưa đặt model cho: {', '.join(unset)}" if unset else "đã đặt",
                "Leader đề xuất model, chủ dự án duyệt; lấy ID thật từ `opencode models` / Orca")
            mode = team.get("reviewer_must_differ_from_coder", "model")
            rev = role_cfg(ctx, "reviewer")
            clash = [a["id"] for a in ctx.profile.get("apps", [])
                     if mode != "none" and identity_value(mode, rev)
                     and identity_value(mode, rev) == identity_value(mode, coder_for(ctx, a["id"]))]
            if mode != "none" and not identity_value(mode, rev):
                add("reviewer independence", "WARNING", f"chưa đặt {'model' if mode == 'family' else mode} cho reviewer nên chưa kiểm tra được")
            else:
                add("reviewer independence", "WARNING" if clash else "READY",
                    f"reviewer trùng {mode} với coder của {', '.join(clash)}" if clash else f"khác {mode} (theo profile)")
        except CliError:
            pass
    for rel, tool in (("opencode.json", "OpenCode permissions"), (".claude/settings.json", "Claude permissions")):
        p = ctx.root / rel
        level, detail = "WARNING", "thiếu"
        if p.exists():
            try:
                json.loads(p.read_text(encoding="utf-8"))
                level, detail = "READY", "có (PARTIAL: chỉ chặn theo pattern lệnh)"
            except json.JSONDecodeError:
                level, detail = "BLOCKED", "JSON lỗi"
        add(tool, level, detail)
    add("GitHub branch protection", "WARNING", "không kiểm tra được từ CLI — cần bật ruleset cho nhánh tích hợp trên GitHub",
        "Settings → Rules: require PR, block force-push, require status checks")
    levels = [c["level"] for c in checks]
    overall = "BLOCKED" if "BLOCKED" in levels else ("WARNING" if "WARNING" in levels else "READY")
    if args.json:
        print(json.dumps({"overall": overall, "checks": checks}, ensure_ascii=False, indent=2))
    else:
        icon = {"READY": "OK  ", "WARNING": "WARN", "BLOCKED": "FAIL"}
        for c in checks:
            line = f"[{icon[c['level']]}] {c['check']}: {c['detail']}"
            if c["level"] != "READY" and c["fix"]:
                line += f"\n        → {c['fix']}"
            print(line)
        print(f"\nOVERALL: {overall}")
    return 3 if overall == "BLOCKED" else 0


# ----------------------------------------------------------------------------- commands: plan

def cmd_plan_check(ctx: Ctx, args) -> int:
    plan = load_json(Path(args.file))
    errors, warnings, waves = check_plan(ctx, plan)
    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors, "warnings": warnings, "waves": waves}, ensure_ascii=False, indent=2))
    else:
        print(f"PLAN CHECK: {'PASS' if not errors else 'FAILED'} ({len(plan.get('tasks', []))} task)")
        for e in errors:
            print(f"ERROR: {e}")
        for w in warnings:
            print(f"WARNING: {w}")
        for i, wave in enumerate(waves, 1):
            print(f"Đợt {i}: {', '.join(wave)}")
    return 0 if not errors else 1


def cmd_plan_import(ctx: Ctx, args) -> int:
    plan = load_json(Path(args.file))
    errors, warnings, waves = check_plan(ctx, plan)
    if errors:
        for e in errors:
            print(f"ERROR: {e}")
        print("PLAN IMPORT: dừng — sửa lỗi bằng `plan check` trước")
        return 1
    order = [k for wave in waves for k in wave]
    by_key = {t["key"]: t for t in plan["tasks"]}
    created, kept = [], []
    with StateLock(ctx):
        existing = {t["key"]: t for t in load_tasks(ctx) if t.get("plan_id") == plan["plan_id"]}
        key_to_id = {k: t["task_id"] for k, t in existing.items()}
        for k in order:
            if k in existing:
                kept.append(existing[k]["task_id"])
                continue
            t = by_key[k]
            task_id = next_task_id(ctx) if not args.dry_run else f"T-new-{len(created) + 1}"
            key_to_id[k] = task_id
            stamp = now_iso()
            record = {
                "task_id": task_id, "plan_id": plan["plan_id"], "key": k, "title": t["title"],
                "type": t.get("type", "feature"), "app": t["app"], "milestone": t.get("milestone"),
                "priority": t.get("priority", "medium"), "status": "READY", "objective": t["objective"],
                "paths": t["paths"], "forbidden_paths": t.get("forbidden_paths", []),
                "depends_on": [key_to_id[d] for d in t.get("depends_on", [])],
                "acceptance_criteria": t["acceptance_criteria"], "test_plan": t.get("test_plan", []),
                "context_refs": t.get("context_refs", []), "notes": t.get("notes", ""), "bug": t.get("bug"),
                "branch": ctx.framework["git_defaults"]["task_branch_pattern"].format(task_id=task_id, slug=slugify(t["title"])),
                "role": t.get("role", "coder"), "risk": t.get("risk", "medium"),
                "owner_approval": t.get("owner_approval", t.get("role") == "designer"), "owner_approved": None,
                "coder": coder_for(ctx, t["app"], {"agent": t.get("agent", ""), "model": t.get("model", "")}, t.get("role", "coder")),
                "reviewer": {}, "orca": {}, "head_sha": None, "review_rounds": 0, "merge_conflict_rounds": 0,
                "reviews": [], "pr": None, "merged_sha": None, "blocked_reason": None,
                "created_at": stamp, "updated_at": stamp,
                "history": [{"ts": stamp, "from": None, "to": "READY", "reason": f"imported from plan {plan['plan_id']}"}],
            }
            if not args.dry_run:
                write_json(task_file(ctx, task_id), record)
                append_event(ctx, "task.created", task_id, {"plan_id": plan["plan_id"], "key": k})
            created.append(task_id)
    for w in warnings:
        print(f"WARNING: {w}")
    print(f"PLAN IMPORT{' (dry-run)' if args.dry_run else ''}: tạo {len(created)} task, giữ nguyên {len(kept)} task")
    for tid in created:
        print(f"  + {tid}")
    return 0


# ----------------------------------------------------------------------------- commands: run

def cmd_run_set(ctx: Ctx, args) -> int:
    with StateLock(ctx):
        info = run_info(ctx)
        if info.get("run_id") and info["run_id"] != args.run_id and not args.replace:
            raise CliError(f"đã có Run {info['run_id']} — mỗi kế hoạch chỉ 1 coordinator/1 Run. Dùng --replace nếu chủ dự án đồng ý")
        info = {"run_id": args.run_id, "coordinator": "leader", "operating_profile": ctx.framework["operating_profile"],
                "set_at": now_iso()}
        write_json(ctx.run_path, info)
        append_event(ctx, "run.bound", None, {"run_id": args.run_id})
    print(f"Run hiện tại: {args.run_id}")
    return 0


def cmd_run_show(ctx: Ctx, args) -> int:
    info = run_info(ctx)
    emit(info, args.json, json.dumps(info, ensure_ascii=False, indent=2) if info else "Chưa có Run (orca orchestration run-create …)")
    return 0


# ----------------------------------------------------------------------------- commands: task

def fmt_task_line(t: dict) -> str:
    pr = f" PR#{t['pr']['number']}" if t.get("pr") and t["pr"].get("number") else ""
    extra = f" — {t['blocked_reason']}" if t["status"] == "BLOCKED" and t.get("blocked_reason") else ""
    return f"{t['task_id']} [{t['status']}] {t['app']}: {t['title']}{pr}{extra}"


def cmd_task_list(ctx: Ctx, args) -> int:
    tasks = load_tasks(ctx)
    if args.status:
        tasks = [t for t in tasks if t["status"] == args.status.upper()]
    emit(tasks, args.json, "\n".join(fmt_task_line(t) for t in tasks) or "(không có task)")
    return 0


def cmd_task_show(ctx: Ctx, args) -> int:
    t = load_task(ctx, args.id)
    print(json.dumps(t, ensure_ascii=False, indent=2))
    return 0


def dispatch_blocker(ctx: Ctx, task: dict, tasks: List[dict], picked: List[dict]) -> Optional[str]:
    """Return why `task` cannot be dispatched now (None = OK)."""
    by_id = {t["task_id"]: t for t in tasks}
    cap = int(ctx.profile.get("team", {}).get("max_parallel_coders", 1))
    busy = [t for t in tasks if t["status"] in CODER_BUSY_STATES and t["task_id"] != task["task_id"]]
    active = [t for t in tasks if t["status"] in ACTIVE_STATES and t["task_id"] != task["task_id"]]
    ok, missing = deps_satisfied(ctx, task, by_id)
    if not ok:
        return f"chờ merge: {', '.join(missing)}"
    clash = next((o["task_id"] for o in active + picked
                  if any(paths_overlap(a, b) for a in task["paths"] for b in o["paths"])), None)
    if clash:
        return f"chồng path với {clash} đang chạy"
    if len(busy) + len(picked) >= cap:
        return f"đủ {cap} coder song song"
    return None


def compute_ready(ctx: Ctx) -> Tuple[List[dict], List[dict]]:
    tasks = load_tasks(ctx)
    picked, skipped = [], []
    for t in sorted((t for t in tasks if t["status"] == "READY"),
                    key=lambda x: (PRIORITY_ORDER.get(x.get("priority", "medium"), 2), x["task_id"])):
        reason = dispatch_blocker(ctx, t, tasks, picked)
        if reason:
            skipped.append({"task_id": t["task_id"], "reason": reason})
        else:
            picked.append(t)
    return picked, skipped


def cmd_task_ready(ctx: Ctx, args) -> int:
    picked, skipped = compute_ready(ctx)
    data = {"dispatch_now": [{"task_id": t["task_id"], "app": t["app"], "branch": t["branch"], **t["coder"]} for t in picked],
            "waiting": skipped}
    lines = ["Dispatch ngay:"] + [f"  {t['task_id']} ({t['app']}) branch={t['branch']} agent={t['coder'].get('agent') or '?'} "
                                  f"model={t['coder'].get('model') or '?'}" for t in picked]
    if not picked:
        lines.append("  (không có)")
    if skipped:
        lines += ["Chưa chạy được:"] + [f"  {s['task_id']}: {s['reason']}" for s in skipped]
    emit(data, args.json, "\n".join(lines))
    return 0


def render(template: str, values: Dict[str, str]) -> str:
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values.get(m.group(1), m.group(0)), template)


def command_lines(ctx: Ctx, app: dict) -> str:
    gates = ctx.profile.get("quality_gates", {})
    required = gates.get("required_commands", [])
    lines = []
    for name in required:
        cmd = app.get("commands", {}).get(name, "")
        if cmd:
            lines.append(f"- {name}: `{cmd}`")
        elif not gates.get("skip_empty_commands", True):
            lines.append(f"- {name}: (chưa khai báo — hỏi Leader)")
    return "\n".join(lines) or "- (profile chưa khai báo lệnh — dùng lệnh test có sẵn của app và ghi rõ trong báo cáo)"


def last_review(task: dict) -> Optional[dict]:
    return task["reviews"][-1] if task.get("reviews") else None


def brief_values(ctx: Ctx, task: dict, role: str) -> Dict[str, str]:
    app = ctx.app(task["app"])
    by_id = {t["task_id"]: t for t in load_tasks(ctx)}
    bug = task.get("bug") or {}
    bug_md = ""
    if bug:
        bug_md = ("\n## Bug\n- Bước tái hiện:\n" + "\n".join(f"  {i}. {s}" for i, s in enumerate(bug.get("steps_to_reproduce", []), 1))
                  + f"\n- Expected: {bug.get('expected', '')}\n- Actual: {bug.get('actual', '')}\n"
                  + (bullets(bug.get("evidence", [])) + "\n" if bug.get("evidence") else ""))
    rev = last_review(task) or {}
    round_no = task["review_rounds"] + 1 if role == "reviewer" else max(task["review_rounds"], 1)
    if role == "conflict":
        round_no = task["merge_conflict_rounds"]
    return {
        "task_id": task["task_id"], "title": task["title"], "app": task["app"], "app_path": app["path"],
        "app_guide": app.get("guide", "(chưa có guide)"), "branch": task["branch"],
        "base": f"{ctx.remote}/{ctx.integration_branch}", "integration_branch": ctx.integration_branch,
        "priority": task.get("priority", "medium"), "objective": task["objective"],
        "paths": bullets([f"`{p}`" for p in task["paths"]]),
        "forbidden_paths": bullets([f"`{p}`" for p in task.get("forbidden_paths", [])]),
        "acceptance_criteria": "\n".join(f"- [ ] {a}" for a in task["acceptance_criteria"]),
        "test_plan": bullets(task.get("test_plan", [])), "commands": command_lines(ctx, app),
        "context_refs": bullets([f"`{c}`" for c in task.get("context_refs", [])]),
        "depends_on": bullets([f"{d} — {by_id.get(d, {}).get('title', '?')} (merged `{(by_id.get(d, {}).get('merged_sha') or '')[:10]}`)"
                               for d in task.get("depends_on", [])]),
        "notes": task.get("notes") or "—", "bug": bug_md, "head_sha": task.get("head_sha") or "(chưa có)",
        "round": str(round_no),
        "review_branch": ctx.framework["git_defaults"]["review_branch_pattern"].format(task_id=task["task_id"], round=round_no),
        "report_path": rev.get("report_copy", "(không có)"),
        "findings": bullets([f"[{f['severity']}] {f['text']}" for f in rev.get("findings", [])],
                            "- (xem report đầy đủ)"),
        "pr_url": (task.get("pr") or {}).get("url", "(chưa có PR)"),
        "conflict_note": task.get("conflict_note") or "—",
        "role": task.get("role", "coder"),
        "role_prompt": ".agent-team/prompts/designer.md" if task.get("role") == "designer" else ".agent-team/prompts/coder.md",
    }


def cmd_task_brief(ctx: Ctx, args) -> int:
    task = load_task(ctx, args.id)
    tpl_name = {"coder": "brief-coder.md", "fix": "brief-fix.md", "reviewer": "brief-reviewer.md",
                "conflict": "brief-conflict.md", "bug-analyzer": "brief-bug-analyzer.md"}[args.role]
    if args.role == "fix" and not last_review(task):
        raise CliError("chưa có review nào để tạo brief sửa")
    values = brief_values(ctx, task, args.role)
    text = render((ctx.templates / tpl_name).read_text(encoding="utf-8"), values)
    if not args.write:
        print(text)
        return 0
    path = ctx.briefs_dir / f"{task['task_id']}-{args.role}-r{values['round']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    role_key = {"coder": "coder", "fix": "coder", "reviewer": "reviewer", "conflict": "reviewer", "bug-analyzer": "bug_analyzer"}[args.role]
    who = task["coder"] if role_key == "coder" else (reviewer_for(ctx, task) if role_key == "reviewer" else role_cfg(ctx, role_key))
    info = {"brief": str(path), "branch": task["branch"], "base": values["base"], "agent": who.get("agent"),
            "model": who.get("model")}
    if args.role in ("reviewer", "conflict"):
        info.update({"review_branch": values["review_branch"], "review_base": f"{ctx.remote}/{task['branch']}"})
    if args.role == "fix":
        info["send_to_dispatch"] = (task.get("orca") or {}).get("dispatch_id")
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


def check_sha(value: str) -> str:
    if not SHA_RE.match(value or ""):
        raise CliError(f"SHA không hợp lệ: {value}")
    return value.lower()


def same_sha(a: Optional[str], b: Optional[str]) -> bool:
    if not a or not b:
        return False
    n = min(len(a), len(b))
    return n >= 7 and a[:n].lower() == b[:n].lower()


def cmd_task_start(ctx: Ctx, args) -> int:
    with StateLock(ctx):
        task = load_task(ctx, args.id)
        if task["status"] == "READY":
            reason = dispatch_blocker(ctx, task, load_tasks(ctx), [])
            if reason:
                raise CliError(f"{task['task_id']} chưa được dispatch: {reason}")
        orca = task.setdefault("orca", {})
        if args.dispatch:
            orca.setdefault("dispatches", []).append({"dispatch_id": args.dispatch, "orca_task_id": args.orca_task, "ts": now_iso()})
            orca["dispatch_id"] = args.dispatch
        if args.orca_task:
            orca["task_id"] = args.orca_task
        if args.worktree:
            orca["worktree"] = args.worktree
        if args.agent or args.model:
            task["coder"] = {"agent": args.agent or task["coder"].get("agent"), "model": args.model or task["coder"].get("model")}
        if not orca.get("dispatch_id"):
            raise CliError("cần --dispatch <dispatch_id> (lấy từ receipt của worker-start)")
        transition(ctx, task, "IN_PROGRESS", args.reason or "dispatched via Orca",
                   {"dispatch_id": orca.get("dispatch_id"), "coder": task["coder"]})
        save_task(ctx, task)
    print(f"{task['task_id']} → IN_PROGRESS (dispatch {orca.get('dispatch_id')})")
    return 0


def cmd_task_submit(ctx: Ctx, args) -> int:
    sha = check_sha(args.sha)
    if args.tests == "fail":
        raise CliError("Coder báo test fail — không chuyển REVIEW; gửi lại Coder sửa (hoặc `task block` nếu cần quyết định)")
    gates = ctx.profile.get("quality_gates", {})
    if gates.get("require_tests_on_submit") and args.tests != "pass" and not args.ci_url:
        raise CliError("profile.quality_gates.require_tests_on_submit=true: cần --tests pass hoặc --ci-url (CI xanh trên đúng SHA)")
    with StateLock(ctx):
        task = load_task(ctx, args.id)
        task["head_sha"] = sha
        evidence = {k: v for k, v in (("tests", args.tests), ("tests_note", args.tests_note), ("ci_url", args.ci_url)) if v}
        if evidence:
            evidence["head_sha"] = sha
            task["submit_evidence"] = evidence
        transition(ctx, task, "REVIEW", args.reason or "coder worker_done succeeded", {"head_sha": sha, **evidence})
        save_task(ctx, task)
    print(f"{task['task_id']} → REVIEW @ {sha[:12]} (vòng review kế tiếp: {task['review_rounds'] + 1})")
    return 0


def cmd_task_usage(ctx: Ctx, args) -> int:
    """Record token/cost reported by Orca/provider for one dispatch (optional, never estimated by the framework)."""
    fields = {"input_tokens": args.input_tokens, "output_tokens": args.output_tokens,
              "cache_read_tokens": args.cache_read_tokens, "cache_write_tokens": args.cache_write_tokens, "cost": args.cost}
    if all(v is None for v in fields.values()):
        raise CliError("cần ít nhất một số liệu: --input-tokens/--output-tokens/--cache-read-tokens/--cache-write-tokens/--cost")
    with StateLock(ctx):
        task = load_task(ctx, args.id)
        entry = {k: v for k, v in fields.items() if v is not None}
        entry.update({"role": args.role, "agent": args.agent or "", "model": args.model or "", "estimated": bool(args.estimated),
                      "review_round": task["review_rounds"], "note": args.note or "", "ts": now_iso()})
        task.setdefault("usage", []).append(entry)
        append_event(ctx, "task.usage", task["task_id"], entry)
        save_task(ctx, task)
    print(f"{task['task_id']}: đã ghi usage ({args.role}) — tổng {len(task['usage'])} bản ghi")
    return 0


def parse_findings(text: str) -> List[dict]:
    out = []
    for line in text.splitlines():
        m = FINDING_RE.match(line)
        if m and "path/to/file.ext" not in line:
            out.append({"severity": m.group(1).upper(), "text": m.group(2).strip()})
    return out


def cmd_task_review(ctx: Ctx, args) -> int:
    sha = check_sha(args.sha)
    with StateLock(ctx):
        task = load_task(ctx, args.id)
        if task["status"] != "REVIEW":
            raise CliError(f"{task['task_id']} đang {task['status']}, không ở REVIEW")
        if not same_sha(sha, task.get("head_sha")):
            raise CliError(f"review ở SHA {sha[:12]} nhưng head đang review là {(task.get('head_sha') or '?')[:12]} — review lại đúng commit")
        mode = ctx.profile.get("team", {}).get("reviewer_must_differ_from_coder", "model")
        reviewer = {"agent": args.reviewer_agent or "", "model": args.reviewer_model or ""}
        if mode != "none":
            flag = "model" if mode == "family" else mode
            if not identity_value(mode, reviewer):
                raise CliError(f"cần --reviewer-{flag} để kiểm tra tính độc lập")
            if identity_value(mode, reviewer) == identity_value(mode, task["coder"]):
                raise CliError(f"reviewer trùng {mode} với coder ({identity_value(mode, reviewer)}) — vi phạm review độc lập")
        expected = reviewer_for(ctx, task)
        if expected.get("model") and reviewer["model"] and reviewer["model"] != expected["model"] and not args.accept_reviewer_mismatch:
            raise CliError(f"task risk={task.get('risk', 'medium')} cần reviewer model '{expected['model']}', nhận '{reviewer['model']}' "
                           "(không hạ cấp review; dùng --accept-reviewer-mismatch nếu chủ dự án đồng ý)")
        report = Path(args.report)
        if not report.exists():
            raise CliError(f"không thấy report {report}")
        text = report.read_text(encoding="utf-8")
        findings = parse_findings(text)
        blocking = [f for f in findings if f["severity"] in ("BLOCKER", "MAJOR")]
        if args.verdict == "pass" and (args.tests != "pass" or blocking):
            raise CliError("verdict pass nhưng tests fail hoặc report còn finding BLOCKER/MAJOR — kiểm tra lại report")
        round_no = task["review_rounds"] + 1
        copy = ctx.reports_dir / f"{task['task_id']}-review-r{round_no}.md"
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_text(text, encoding="utf-8")
        task["review_rounds"] = round_no
        task["reviewer"] = reviewer
        task.setdefault("reviews", []).append({
            "round": round_no, "verdict": args.verdict, "tests": args.tests, "head_sha": sha, "reviewer": reviewer,
            "report_copy": str(copy), "findings": findings, "ts": now_iso()})
        if args.verdict == "pass":
            transition(ctx, task, "APPROVED", f"review r{round_no} pass", {"head_sha": sha, "report": str(copy)})
        elif round_no >= max_review_rounds(ctx, task):
            transition(ctx, task, "BLOCKED", f"vượt max_review_rounds ({round_no}) — cần chủ dự án quyết định",
                       {"report": str(copy)})
        else:
            transition(ctx, task, "CHANGES_REQUESTED", f"review r{round_no}: {len(findings)} finding", {"report": str(copy)})
        save_task(ctx, task)
    print(f"{task['task_id']} → {task['status']} (review vòng {round_no}, {len(findings)} finding)")
    return 0


def cmd_task_pr(ctx: Ctx, args) -> int:
    with StateLock(ctx):
        task = load_task(ctx, args.id)
        rev = last_review(task)
        if not rev or rev["verdict"] != "pass" or not same_sha(rev["head_sha"], task.get("head_sha")):
            raise CliError("chưa có review pass cho head SHA hiện tại — không mở PR")
        task["pr"] = {"url": args.url, "number": args.number, "opened_at": now_iso()}
        transition(ctx, task, "PR_OPEN", "PR opened", {"pr": task["pr"]})
        save_task(ctx, task)
    print(f"{task['task_id']} → PR_OPEN {args.url}")
    return 0


def cmd_task_conflict(ctx: Ctx, args) -> int:
    with StateLock(ctx):
        task = load_task(ctx, args.id)
        task["merge_conflict_rounds"] += 1
        task["conflict_note"] = args.note
        if task["merge_conflict_rounds"] > max_conflict_rounds(ctx, task):
            transition(ctx, task, "BLOCKED", f"vượt max_merge_conflict_rounds — {args.note}")
        else:
            transition(ctx, task, "MERGE_CONFLICT", args.note)
        save_task(ctx, task)
    print(f"{task['task_id']} → {task['status']} (conflict vòng {task['merge_conflict_rounds']})")
    return 0


def cmd_task_merged(ctx: Ctx, args) -> int:
    sha = check_sha(args.sha)
    with StateLock(ctx):
        task = load_task(ctx, args.id)
        rev = last_review(task)
        if not task.get("pr"):
            raise CliError("task chưa có PR")
        if not rev or rev["verdict"] != "pass" or not same_sha(rev["head_sha"], task.get("head_sha")):
            raise CliError("review pass không khớp head SHA hiện tại — không ghi nhận merge")
        appr = task.get("owner_approved")
        if task.get("owner_approval") and not (appr and same_sha(appr.get("head_sha"), task.get("head_sha"))):
            raise CliError("task cần chủ dự án duyệt (giao diện/thiết kế) đúng head SHA hiện tại — chạy `task approve` sau khi chủ dự án đồng ý, TRƯỚC khi merge PR")
        task["merged_sha"] = sha
        transition(ctx, task, "MERGED", f"merged into {ctx.integration_branch}", {"merged_sha": sha, "pr": task["pr"]})
        save_task(ctx, task)
    unblocked, _ = compute_ready(ctx)
    print(f"{task['task_id']} → MERGED @ {sha[:12]}")
    if unblocked:
        print("Có thể dispatch tiếp: " + ", ".join(t["task_id"] for t in unblocked))
    return 0


def cmd_task_approve(ctx: Ctx, args) -> int:
    with StateLock(ctx):
        task = load_task(ctx, args.id)
        if task["status"] not in ("APPROVED", "PR_OPEN"):
            raise CliError(f"{task['task_id']} đang {task['status']} — chỉ ghi duyệt khi đã qua review (APPROVED/PR_OPEN)")
        if not task.get("head_sha"):
            raise CliError("task chưa có head SHA")
        task["owner_approved"] = {"head_sha": task["head_sha"], "note": args.note, "ts": now_iso()}
        append_event(ctx, "task.owner_approved", task["task_id"], {"head_sha": task["head_sha"], "note": args.note}, actor="owner")
        save_task(ctx, task)
    print(f"{task['task_id']}: chủ dự án đã duyệt @ {task['head_sha'][:12]} — có thể merge PR")
    return 0


def cmd_task_block(ctx: Ctx, args) -> int:
    with StateLock(ctx):
        task = load_task(ctx, args.id)
        transition(ctx, task, "BLOCKED", args.reason)
        save_task(ctx, task)
    print(f"{task['task_id']} → BLOCKED: {args.reason}")
    return 0


def cmd_task_set(ctx: Ctx, args) -> int:
    with StateLock(ctx):
        task = load_task(ctx, args.id)
        if args.max_review_rounds is not None:
            task["max_review_rounds"] = args.max_review_rounds
            append_event(ctx, "task.limit_changed", task["task_id"], {"max_review_rounds": args.max_review_rounds, "reason": args.reason})
        if args.max_merge_conflict_rounds is not None:
            task["max_merge_conflict_rounds"] = args.max_merge_conflict_rounds
            append_event(ctx, "task.limit_changed", task["task_id"],
                         {"max_merge_conflict_rounds": args.max_merge_conflict_rounds, "reason": args.reason})
        if args.status:
            transition(ctx, task, args.status.upper(), args.reason)
        save_task(ctx, task)
    print(f"{task['task_id']}: {task['status']}")
    return 0


# ----------------------------------------------------------------------------- commands: pr-body / report

def extract_section(text: str, heading_prefix: str) -> str:
    lines, out, on = text.splitlines(), [], False
    for line in lines:
        if line.startswith("## "):
            if on:
                break
            on = line[3:].strip().lower().startswith(heading_prefix.lower())
            continue
        if on:
            out.append(line)
    return "\n".join(out).strip()


def cmd_pr_body(ctx: Ctx, args) -> int:
    task = load_task(ctx, args.id)
    rev = last_review(task)
    if not rev or rev["verdict"] != "pass":
        raise CliError("task chưa có review pass")
    report_text = Path(rev["report_copy"]).read_text(encoding="utf-8") if Path(rev["report_copy"]).exists() else ""
    code, log = run_cmd(["git", "log", "--no-merges", "--format=- %s",
                         f"{ctx.remote}/{ctx.integration_branch}..{ctx.remote}/{task['branch']}"], cwd=ctx.root)
    commits = log if code == 0 and log else "- (xem tab Commits của PR)"
    tests = extract_section(report_text, "Lệnh kiểm tra") or "(xem review report)"
    all_findings = [f for r in task.get("reviews", []) for f in r.get("findings", [])]
    review_summary = (f"Review độc lập bởi **{rev['reviewer'].get('agent') or '?'} / {rev['reviewer'].get('model') or '?'}** — "
                      f"**pass** ở vòng {rev['round']} tại `{rev['head_sha'][:12]}`; tests: {rev['tests']}.")
    if len(task.get("reviews", [])) > 1:
        review_summary += f"\nĐã xử lý {len(all_findings)} finding qua {len(task['reviews']) - 1} vòng sửa."
    by_id = {t["task_id"]: t for t in load_tasks(ctx)}
    dependents = [t["task_id"] for t in by_id.values() if task["task_id"] in t.get("depends_on", [])]
    related = []
    if task.get("depends_on"):
        related.append("Phụ thuộc: " + ", ".join(f"{d} ({by_id.get(d, {}).get('title', '?')})" for d in task["depends_on"]))
    if dependents:
        related.append("Mở khóa: " + ", ".join(dependents))
    values = {
        "title": task["title"], "task_id": task["task_id"], "app": task["app"], "type": task.get("type", "feature"),
        "milestone_line": f" · **Milestone:** {task['milestone']}" if task.get("milestone") else "",
        "objective": task["objective"], "commit_summary": commits,
        "acceptance_criteria_checked": "\n".join(f"- [x] {a}" for a in task["acceptance_criteria"]),
        "test_evidence": tests, "review_summary": review_summary,
        "risk_notes": task.get("notes") or "Không có rủi ro đặc biệt ngoài phạm vi task; không đổi contract dùng chung.",
        "related": "\n".join(f"- {r}" for r in related) or "- —",
        "coder": f"{task['coder'].get('agent') or '?'} / {task['coder'].get('model') or '?'}",
        "reviewer": f"{rev['reviewer'].get('agent') or '?'} / {rev['reviewer'].get('model') or '?'}",
        "head_sha": rev["head_sha"][:12],
    }
    body = render((ctx.templates / "pr-body.md").read_text(encoding="utf-8"), values)
    type_map = {"feature": "feat", "bug": "fix", "refactor": "refactor", "test": "test", "docs": "docs", "chore": "chore"}
    title = f"{type_map.get(task.get('type', 'feature'), 'feat')}({task['app']}): {task['title']} [{task['task_id']}]"
    if args.write:
        path = ctx.briefs_dir / f"{task['task_id']}-pr-body.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        print(json.dumps({"title": title, "body_file": str(path), "base": ctx.integration_branch, "head": task["branch"]},
                         ensure_ascii=False, indent=2))
    else:
        print(f"TITLE: {title}\n\n{body}")
    return 0


def model_stats(tasks: List[dict]) -> List[dict]:
    """Aggregate review outcomes per coder agent/model. Token/cost data is not collected by this framework."""
    rows: Dict[str, dict] = {}
    for t in tasks:
        who = t.get("coder") or {}
        key = f"{who.get('agent') or '?'}/{who.get('model') or '?'}"
        r = rows.setdefault(key, {"coder": key, "tasks": 0, "reviewed": 0, "first_pass": 0, "merged": 0, "blocked": 0, "review_rounds": 0, "conflicts": 0})
        r["tasks"] += 1
        r["conflicts"] += t.get("merge_conflict_rounds", 0)
        r["review_rounds"] += t.get("review_rounds", 0)
        if t.get("reviews"):
            r["reviewed"] += 1
            r["first_pass"] += 1 if t["reviews"][0]["verdict"] == "pass" else 0
        r["merged"] += 1 if t["status"] in ("MERGED", "DONE") else 0
        r["blocked"] += 1 if t["status"] == "BLOCKED" else 0
        # token/cost only from entries recorded via `task usage` (never estimated here)
        for u in t.get("usage", []):
            if u.get("role", "coder") != "coder":
                if u.get("cost") is not None:
                    r["other_roles_cost"] = round(r.get("other_roles_cost", 0.0) + u["cost"], 6)
                continue
            for src, dst in (("input_tokens", "tokens_in"), ("output_tokens", "tokens_out"), ("cache_read_tokens", "tokens_cache_read")):
                if u.get(src) is not None:
                    r[dst] = r.get(dst, 0) + u[src]
            if u.get("cost") is not None:
                r["cost"] = round(r.get("cost", 0.0) + u["cost"], 6)
    for r in rows.values():
        r["first_pass_rate"] = round(r["first_pass"] / r["reviewed"], 2) if r["reviewed"] else None
        r["avg_review_rounds"] = round(r["review_rounds"] / r["reviewed"], 2) if r["reviewed"] else None
        r["cost_per_merged"] = round(r["cost"] / r["merged"], 4) if r.get("cost") is not None and r["merged"] else None
    return sorted(rows.values(), key=lambda x: x["coder"])


def cmd_report(ctx: Ctx, args) -> int:
    tasks = load_tasks(ctx)
    if args.by_model:
        stats = model_stats(tasks)
        if args.json:
            print(json.dumps(stats, ensure_ascii=False, indent=2))
            return 0
        print("Theo coder (agent/model) — token/chi phí chỉ có nếu đã ghi bằng `task usage` (số thật từ Orca/provider, không ước đoán):")
        for r in stats:
            line = (f"  {r['coder']}: {r['tasks']} task, merged {r['merged']}, blocked {r['blocked']}, "
                    f"qua review ngay vòng 1: {r['first_pass_rate'] if r['first_pass_rate'] is not None else 'n/a'}, "
                    f"vòng review TB: {r['avg_review_rounds'] if r['avg_review_rounds'] is not None else 'n/a'}, conflict: {r['conflicts']}")
            if "cost" in r or "tokens_in" in r:
                line += (f", tokens in/out/cache: {r.get('tokens_in', 'n/a')}/{r.get('tokens_out', 'n/a')}/{r.get('tokens_cache_read', 'n/a')}"
                         f", chi phí: {r.get('cost', 'n/a')}"
                         + (f", chi phí/task merged: {r['cost_per_merged']}" if r.get("cost_per_merged") is not None else ""))
            print(line)
        if not stats:
            print("  (chưa có task)")
        return 0
    counts: Dict[str, int] = {}
    for t in tasks:
        counts[t["status"]] = counts.get(t["status"], 0) + 1
    picked, skipped = compute_ready(ctx) if tasks else ([], [])
    data = {"run": run_info(ctx), "counts": counts, "tasks": [
        {k: t.get(k) for k in ("task_id", "app", "status", "title", "branch", "review_rounds", "blocked_reason")}
        | {"pr": (t.get("pr") or {}).get("url"), "merged_sha": t.get("merged_sha")} for t in tasks],
        "dispatch_now": [t["task_id"] for t in picked], "waiting": skipped}
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    run = data["run"]
    print(f"Run: {run.get('run_id') or '(chưa tạo)'} · profile {ctx.framework['operating_profile']}")
    print("Tổng: " + (", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "0 task"))
    for app in [a["id"] for a in ctx.profile.get("apps", [])]:
        rows = [t for t in tasks if t["app"] == app]
        if rows:
            print(f"\n[{app}]")
            for t in rows:
                print("  " + fmt_task_line(t))
    blocked = [t for t in tasks if t["status"] == "BLOCKED"]
    if blocked:
        print("\nCần chủ dự án quyết định:")
        for t in blocked:
            print(f"  {t['task_id']}: {t.get('blocked_reason')}")
    if picked:
        print("\nCó thể dispatch ngay: " + ", ".join(t["task_id"] for t in picked))
    return 0


# ----------------------------------------------------------------------------- commands: hooks / init

def cmd_hooks_install(ctx: Ctx, args) -> int:
    hook = ctx.base / "hooks" / "pre-push"
    if not hook.exists():
        raise CliError("thiếu .agent-team/hooks/pre-push")
    if args.dry_run:
        print("Sẽ chạy: git config core.hooksPath .agent-team/hooks")
        return 0
    hook.chmod(hook.stat().st_mode | 0o111)
    code, out = run_cmd(["git", "config", "core.hooksPath", ".agent-team/hooks"], cwd=ctx.root)
    if code != 0:
        raise CliError(out)
    print("Đã cài pre-push guard (áp cho mọi worktree của repo). Mức: PARTIAL — vẫn cần branch protection trên GitHub.")
    return 0


def iter_files(src: Path):
    if src.is_file():
        yield src
    elif src.is_dir():
        for p in sorted(src.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                yield p


def cmd_init(ctx: Ctx, args) -> int:
    target = Path(args.target).resolve()
    if not target.exists():
        raise CliError(f"không có thư mục {target}")
    if target == ctx.root:
        raise CliError("target trùng với framework source")
    fw = ctx.framework
    actions: List[Tuple[str, Path, Path]] = []  # (kind, src, dst)
    for rel in fw["managed_paths"]:
        for src in iter_files(ctx.root / rel):
            dst = target / src.relative_to(ctx.root)
            if not dst.exists():
                actions.append(("create", src, dst))
            elif dst.read_bytes() == src.read_bytes():
                actions.append(("same", src, dst))
            else:
                actions.append(("upgrade" if args.upgrade else "conflict", src, dst))
    # project-owned: only create when missing
    owned = [(ctx.profile_path, target / ".agent-team/project/profile.json")]
    for src in iter_files(ctx.templates / "project"):
        owned.append((src, target / "docs/project" / src.relative_to(ctx.templates / "project")))
    for src, dst in owned:
        actions.append(("create" if not dst.exists() else "keep", src, dst))
    gi_lines = [".agent-team/state/", ".agent-team/review-reports/", ".agent-team/backups/"]
    gi = target / ".gitignore"
    gi_missing = [l for l in gi_lines if l not in (gi.read_text(encoding="utf-8").splitlines() if gi.exists() else [])]

    summary = {k: [str(d.relative_to(target)) for kind, _, d in actions if kind == k]
               for k in ("create", "upgrade", "conflict", "same", "keep")}
    summary["gitignore_add"] = gi_missing
    if args.json:
        print(json.dumps({"apply": args.apply, **summary}, ensure_ascii=False, indent=2))
    else:
        print(f"INIT {'(APPLY)' if args.apply else '(dry-run — thêm --apply để ghi)'} → {target}")
        for kind, label in (("create", "Tạo mới"), ("upgrade", "Ghi đè (có backup)"), ("conflict", "XUNG ĐỘT — giữ nguyên, cần merge tay"),
                            ("keep", "Giữ nguyên (project-owned)")):
            if summary[kind]:
                print(f"{label}: {len(summary[kind])}")
                for p in summary[kind][:50]:
                    print(f"  {p}")
        if gi_missing:
            print("Bổ sung .gitignore: " + ", ".join(gi_missing))
        if summary["conflict"]:
            print("Gợi ý: so sánh bằng `diff <file> <framework>/<file>`; chạy lại với --upgrade để ghi đè (tự backup).")
    if not args.apply:
        return 0
    backup = target / ".agent-team/backups" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for kind, src, dst in actions:
        if kind not in ("create", "upgrade"):
            continue
        if kind == "upgrade":
            b = backup / dst.relative_to(target)
            b.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dst, b)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    if gi_missing:
        with gi.open("a", encoding="utf-8") as f:
            f.write(("\n" if gi.exists() and gi.read_text(encoding="utf-8") and not gi.read_text(encoding="utf-8").endswith("\n") else "")
                    + "# Agent Team\n" + "\n".join(gi_missing) + "\n")
    print("Xong. Tiếp theo trong repo đích: python3 scripts/agent_team.py hooks install && python3 scripts/agent_team.py doctor")
    return 0


# ----------------------------------------------------------------------------- parser

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="agent_team.py", description="Agent Team Standard — Leader ledger & helpers (ORCA_MANAGED)")
    p.add_argument("--root", help="repository root (mặc định: repo chứa script, hoặc $AGENT_TEAM_ROOT)")
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, func, help_text, parent=sub, json_flag=True):
        sp = parent.add_parser(name, help=help_text)
        sp.set_defaults(func=func)
        if json_flag:
            sp.add_argument("--json", action="store_true", help="xuất JSON")
        return sp

    add("validate", cmd_validate, "kiểm tra framework, profile và task state")
    d = add("doctor", cmd_doctor, "kiểm tra sẵn sàng: READY / WARNING / BLOCKED")
    d.add_argument("--offline", action="store_true", help="bỏ qua kiểm tra cần mạng/runtime (gh auth, orca agents)")

    plan = sub.add_parser("plan", help="kế hoạch của Leader").add_subparsers(dest="plan_cmd", required=True)
    pc = add("check", cmd_plan_check, "kiểm tra plan.json (schema, DAG, path)", plan)
    pc.add_argument("file")
    pi = add("import", cmd_plan_import, "tạo task từ plan.json (idempotent theo plan_id+key)", plan, json_flag=False)
    pi.add_argument("file")
    pi.add_argument("--dry-run", action="store_true")

    run = sub.add_parser("run", help="Orca Run đang điều phối").add_subparsers(dest="run_cmd", required=True)
    rs = add("set", cmd_run_set, "ghi run_id (sau orca orchestration run-create)", run, json_flag=False)
    rs.add_argument("--run-id", required=True)
    rs.add_argument("--replace", action="store_true", help="thay Run cũ (chỉ khi chủ dự án đồng ý)")
    add("show", cmd_run_show, "xem Run hiện tại", run)

    task = sub.add_parser("task", help="sổ task").add_subparsers(dest="task_cmd", required=True)
    tl = add("list", cmd_task_list, "liệt kê task", task)
    tl.add_argument("--status")
    ts = add("show", cmd_task_show, "chi tiết task (JSON)", task, json_flag=False)
    ts.add_argument("id")
    add("ready", cmd_task_ready, "task có thể dispatch ngay (deps đã merge, không chồng path, còn slot)", task)
    tb = add("brief", cmd_task_brief, "render brief cho Orca worker", task, json_flag=False)
    tb.add_argument("id")
    tb.add_argument("--role", choices=["coder", "fix", "reviewer", "conflict", "bug-analyzer"], default="coder")
    tb.add_argument("--write", action="store_true", help="ghi file vào state/briefs và in thông tin dispatch")
    tst = add("start", cmd_task_start, "ghi nhận đã dispatch (→ IN_PROGRESS)", task, json_flag=False)
    tst.add_argument("id")
    tst.add_argument("--dispatch")
    tst.add_argument("--orca-task")
    tst.add_argument("--agent")
    tst.add_argument("--model")
    tst.add_argument("--worktree")
    tst.add_argument("--reason")
    tsu = add("submit", cmd_task_submit, "coder báo xong (→ REVIEW)", task, json_flag=False)
    tsu.add_argument("id")
    tsu.add_argument("--sha", required=True)
    tsu.add_argument("--reason")
    tsu.add_argument("--tests", choices=["pass", "fail", "skipped"], help="kết quả test Coder báo (fail → từ chối chuyển REVIEW)")
    tsu.add_argument("--tests-note", help="lệnh đã chạy / ghi chú ngắn")
    tsu.add_argument("--ci-url", help="CI đã xanh trên đúng SHA (link hoặc ID run)")
    tus = add("usage", cmd_task_usage, "ghi token/chi phí thật của một dispatch (tùy chọn)", task, json_flag=False)
    tus.add_argument("id")
    tus.add_argument("--role", choices=["coder", "reviewer", "designer", "leader", "other"], default="coder")
    tus.add_argument("--agent")
    tus.add_argument("--model")
    tus.add_argument("--input-tokens", type=int)
    tus.add_argument("--output-tokens", type=int)
    tus.add_argument("--cache-read-tokens", type=int)
    tus.add_argument("--cache-write-tokens", type=int)
    tus.add_argument("--cost", type=float, help="chi phí (đơn vị tiền tệ của provider)")
    tus.add_argument("--estimated", action="store_true", help="số liệu là ước tính, không phải provider trả về")
    tus.add_argument("--note")
    tr = add("review", cmd_task_review, "ghi kết quả review (→ APPROVED / CHANGES_REQUESTED / BLOCKED)", task, json_flag=False)
    tr.add_argument("id")
    tr.add_argument("--verdict", choices=["pass", "changes"], required=True)
    tr.add_argument("--sha", required=True)
    tr.add_argument("--tests", choices=["pass", "fail"], required=True)
    tr.add_argument("--report", required=True)
    tr.add_argument("--reviewer-agent")
    tr.add_argument("--reviewer-model")
    tr.add_argument("--accept-reviewer-mismatch", action="store_true")
    tp = add("pr", cmd_task_pr, "ghi nhận PR đã mở (→ PR_OPEN)", task, json_flag=False)
    tp.add_argument("id")
    tp.add_argument("--url", required=True)
    tp.add_argument("--number", type=int)
    tc = add("conflict", cmd_task_conflict, "merge lỗi/conflict (→ MERGE_CONFLICT)", task, json_flag=False)
    tc.add_argument("id")
    tc.add_argument("--note", required=True)
    tm = add("merged", cmd_task_merged, "đã merge vào nhánh tích hợp (→ MERGED)", task, json_flag=False)
    tm.add_argument("id")
    tm.add_argument("--sha", required=True)
    tap = add("approve", cmd_task_approve, "ghi nhận chủ dự án đã duyệt (giao diện/thiết kế) trước khi merge", task, json_flag=False)
    tap.add_argument("id")
    tap.add_argument("--note", required=True, help="chủ dự án đã xem gì / nói gì")
    tbl = add("block", cmd_task_block, "chặn task, chờ quyết định", task, json_flag=False)
    tbl.add_argument("id")
    tbl.add_argument("--reason", required=True)
    tse = add("set", cmd_task_set, "chuyển trạng thái thủ công (DONE, CANCELLED, READY…) có lý do", task, json_flag=False)
    tse.add_argument("id")
    tse.add_argument("--status")
    tse.add_argument("--reason", required=True)
    tse.add_argument("--max-review-rounds", type=int)
    tse.add_argument("--max-merge-conflict-rounds", type=int)

    pb = add("pr-body", cmd_pr_body, "tạo tiêu đề + mô tả PR từ task và review", json_flag=False)
    pb.add_argument("id")
    pb.add_argument("--write", action="store_true")
    rp = add("report", cmd_report, "tổng quan tiến độ cho Leader/chủ dự án")
    rp.add_argument("--by-model", action="store_true", help="thống kê chất lượng theo agent/model của coder")

    hk = sub.add_parser("hooks", help="git hooks").add_subparsers(dest="hooks_cmd", required=True)
    hi = add("install", cmd_hooks_install, "cài pre-push guard (core.hooksPath)", hk, json_flag=False)
    hi.add_argument("--dry-run", action="store_true")

    it = add("init", cmd_init, "cài/nâng cấp framework vào repo khác (mặc định dry-run)")
    it.add_argument("--target", required=True)
    it.add_argument("--apply", action="store_true", help="thực sự ghi file")
    it.add_argument("--upgrade", action="store_true", help="ghi đè file framework-managed đã bị sửa (có backup)")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root or os.environ.get("AGENT_TEAM_ROOT") or SCRIPT_ROOT).resolve()
    ctx = Ctx(root)
    try:
        if args.command == "task" and getattr(args, "status", None) and args.task_cmd == "set":
            args.status = args.status.upper()
        return args.func(ctx, args)
    except CliError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
