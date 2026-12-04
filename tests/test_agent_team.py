"""Tests for scripts/agent_team.py — run with: python3 -m unittest discover -s tests -v

Every test works in a throw-away Git repository created by `init --apply`, so the real
framework repository and its state are never touched.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "agent_team.py"

spec = importlib.util.spec_from_file_location("agent_team", CLI)
agent_team = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent_team)

ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}


def git(cwd, *args, check=True):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=ENV, check=check)


class Workspace:
    """A fresh project repo with the framework installed and a configured profile."""

    def __init__(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="agent-team-test-"))
        self.repo = self.tmp / "project"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        res = self.cli_framework("init", "--target", str(self.repo), "--apply")
        assert res.returncode == 0, res.stdout + res.stderr
        prof_path = self.repo / ".agent-team/project/profile.json"
        prof = json.loads(prof_path.read_text())
        prof["project"]["name"] = "demo"
        prof["team"]["roles"]["coder"]["model"] = "coder-model"
        prof["team"]["roles"]["reviewer"]["model"] = "reviewer-model"
        for app in prof["apps"]:
            app["commands"]["test"] = f"echo test {app['id']}"
        prof_path.write_text(json.dumps(prof, indent=2))

    def cli_framework(self, *args):
        return subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True, env=ENV)

    def cli(self, *args):
        return subprocess.run([sys.executable, str(self.repo / "scripts/agent_team.py"), "--root", str(self.repo), *args],
                              capture_output=True, text=True, env=ENV)

    def write(self, name, data):
        p = self.tmp / name
        p.write_text(json.dumps(data) if not isinstance(data, str) else data, encoding="utf-8")
        return p

    def cleanup(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def task(key, app, paths, deps=None, **extra):
    t = {"key": key, "title": f"Task {key}", "app": app, "objective": "Do something useful",
         "paths": paths, "acceptance_criteria": ["It works as specified"], "depends_on": deps or []}
    t.update(extra)
    return t


def plan(*tasks, plan_id="P1"):
    return {"plan_id": plan_id, "objective": "Build the demo", "tasks": list(tasks)}


STANDARD_PLAN = plan(
    task("BE-CONTRACT", "backend", ["backend/api/contract/"], priority="high"),
    task("BE-USERS", "backend", ["backend/src/users/"], ["BE-CONTRACT"]),
    task("FE-USERS", "frontend", ["frontend/src/users/"], ["BE-CONTRACT"]),
    task("ADMIN-USERS", "admin", ["admin/src/users/"], ["BE-CONTRACT"]),
)

PASS_REPORT = "# Review\n\n## Lệnh kiểm tra đã chạy (QA evidence)\n| `npm test` | 0 | 3s | ok |\n\n## Findings\n- [NIT] backend/x.ts:1 — rename var\n"
CHANGES_REPORT = "# Review\n\n## Findings\n- [MAJOR] backend/src/users/a.ts:10 — missing validation; add check\n"
SHA1 = "a" * 40
SHA2 = "b" * 40


class SchemaValidatorTests(unittest.TestCase):
    def test_required_enum_pattern_ref(self):
        schema = {"type": "object", "required": ["a", "b"], "$defs": {"x": {"type": "string", "pattern": "^x"}},
                  "properties": {"a": {"enum": [1, 2]}, "b": {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/x"}}}}
        self.assertEqual(agent_team.validate_schema({"a": 1, "b": ["xy"]}, schema), [])
        errs = agent_team.validate_schema({"a": 3, "b": ["no"]}, schema)
        self.assertEqual(len(errs), 2)
        self.assertTrue(agent_team.validate_schema({"a": 1}, schema))

    def test_path_overlap(self):
        self.assertTrue(agent_team.paths_overlap("backend/src/", "backend/src/users/**"))
        self.assertFalse(agent_team.paths_overlap("backend/src/users", "backend/src/userspace"))
        self.assertTrue(agent_team.path_within("backend/src/a.ts", "backend/"))
        self.assertFalse(agent_team.path_within("frontend/a.ts", "backend/"))

    def test_slug_vietnamese(self):
        self.assertEqual(agent_team.slugify("Đăng nhập người dùng"), "dang-nhap-nguoi-dung")


class FrameworkRepoTests(unittest.TestCase):
    def test_validate_framework_repo(self):
        res = subprocess.run([sys.executable, str(CLI), "validate"], capture_output=True, text=True, env=ENV)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_json_files_parse(self):
        for p in list((ROOT / ".agent-team").rglob("*.json")) + [ROOT / "opencode.json", ROOT / ".claude/settings.json"]:
            json.loads(p.read_text(encoding="utf-8"))

    def test_core_has_no_product_or_model_hardcoding(self):
        banned = ["deepseek", "gpt-", "opus", "sonnet", "railway", "vercel"]
        core = [ROOT / "AGENTS.md", ROOT / "CLAUDE.md", ROOT / ".agent-team/framework.json"]
        core += list((ROOT / ".agent-team/prompts").glob("*.md")) + list((ROOT / ".agent-team/workflows").glob("*.md"))
        for p in core:
            text = p.read_text(encoding="utf-8").lower()
            for word in banned:
                self.assertNotIn(word, text, f"{word} hardcoded in {p}")


class InitTests(unittest.TestCase):
    def setUp(self):
        self.ws = Workspace()

    def tearDown(self):
        self.ws.cleanup()

    def test_dry_run_writes_nothing(self):
        other = self.ws.tmp / "other"
        other.mkdir()
        res = self.ws.cli_framework("init", "--target", str(other))
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(list(other.iterdir()), [])

    def test_existing_files_are_not_overwritten_without_upgrade(self):
        agents = self.ws.repo / "AGENTS.md"
        agents.write_text("custom project rules\n")
        res = self.ws.cli_framework("init", "--target", str(self.ws.repo), "--apply", "--json")
        data = json.loads(res.stdout.split("\nXong.")[0])
        self.assertIn("AGENTS.md", data["conflict"])
        self.assertEqual(agents.read_text(), "custom project rules\n")
        self.assertIn(".agent-team/project/profile.json", data["keep"])
        res = self.ws.cli_framework("init", "--target", str(self.ws.repo), "--apply", "--upgrade")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotEqual(agents.read_text(), "custom project rules\n")
        backups = list((self.ws.repo / ".agent-team/backups").rglob("AGENTS.md"))
        self.assertEqual(backups[0].read_text(), "custom project rules\n")
        prof = json.loads((self.ws.repo / ".agent-team/project/profile.json").read_text())
        self.assertEqual(prof["project"]["name"], "demo")  # project-owned untouched

    def test_installed_repo_validates(self):
        res = self.ws.cli("validate")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertTrue((self.ws.repo / "docs/project/requirements.md").exists())
        self.assertIn(".agent-team/state/", (self.ws.repo / ".gitignore").read_text())


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.ws = Workspace()

    def tearDown(self):
        self.ws.cleanup()

    def check(self, data):
        res = self.ws.cli("plan", "check", str(self.ws.write("plan.json", data)), "--json")
        return res.returncode, json.loads(res.stdout)

    def test_valid_plan_waves(self):
        code, out = self.check(STANDARD_PLAN)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["waves"][0], ["BE-CONTRACT"])
        self.assertEqual(sorted(out["waves"][1]), ["ADMIN-USERS", "BE-USERS", "FE-USERS"])

    def test_cycle_detected(self):
        code, out = self.check(plan(task("A", "backend", ["backend/a/"], ["B"]), task("B", "backend", ["backend/b/"], ["A"])))
        self.assertEqual(code, 1)
        self.assertTrue(any("vòng lặp" in e for e in out["errors"]))

    def test_unknown_app_missing_dep_and_outside_path(self):
        code, out = self.check(plan(task("A", "mobile", ["mobile/"]), task("B", "backend", ["frontend/x/"], ["NOPE"])))
        self.assertEqual(code, 1)
        joined = " ".join(out["errors"])
        self.assertIn("mobile", joined)
        self.assertIn("NOPE", joined)
        self.assertIn("ngoài app", joined)

    def test_missing_acceptance_criteria_is_error(self):
        bad = task("A", "backend", ["backend/a/"])
        bad["acceptance_criteria"] = []
        code, out = self.check(plan(bad))
        self.assertEqual(code, 1)

    def test_parallel_overlap_warning(self):
        code, out = self.check(plan(task("A", "backend", ["backend/src/"]), task("B", "backend", ["backend/src/users/"])))
        self.assertEqual(code, 0)
        self.assertTrue(any("chồng path" in w for w in out["warnings"]))

    def test_import_is_idempotent(self):
        f = self.ws.write("plan.json", STANDARD_PLAN)
        self.assertEqual(self.ws.cli("plan", "import", str(f)).returncode, 0)
        res = self.ws.cli("plan", "import", str(f))
        self.assertIn("tạo 0 task, giữ nguyên 4 task", res.stdout)
        tasks = json.loads(self.ws.cli("task", "list", "--json").stdout)
        self.assertEqual([t["status"] for t in tasks], ["READY"] * 4)
        be_users = next(t for t in tasks if t["key"] == "BE-USERS")
        self.assertEqual(be_users["depends_on"], ["T-0001"])
        self.assertTrue(be_users["branch"].startswith("task/T-0002-"))
        self.assertEqual(be_users["coder"]["model"], "coder-model")


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.ws = Workspace()
        self.ws.cli("plan", "import", str(self.ws.write("plan.json", STANDARD_PLAN)))
        self.pass_report = self.ws.write("pass.md", PASS_REPORT)
        self.changes_report = self.ws.write("changes.md", CHANGES_REPORT)

    def tearDown(self):
        self.ws.cleanup()

    def ok(self, *args):
        res = self.ws.cli(*args)
        self.assertEqual(res.returncode, 0, f"{args}: {res.stdout}{res.stderr}")
        return res

    def fail(self, *args):
        res = self.ws.cli(*args)
        self.assertEqual(res.returncode, 1, f"{args} should fail: {res.stdout}")
        return res

    def status(self, tid):
        return json.loads(self.ws.cli("task", "show", tid).stdout)["status"]

    def review(self, tid, verdict, sha, report, model="reviewer-model", tests="pass"):
        return self.ws.cli("task", "review", tid, "--verdict", verdict, "--sha", sha, "--tests", tests,
                           "--report", str(report), "--reviewer-agent", "claude", "--reviewer-model", model)

    def to_approved(self, tid, sha=SHA1, dispatch="d-1"):
        self.ok("task", "start", tid, "--dispatch", dispatch, "--orca-task", "o-1")
        self.ok("task", "submit", tid, "--sha", sha)
        self.assertEqual(self.review(tid, "pass", sha, self.pass_report).returncode, 0)

    def test_ready_respects_dependencies(self):
        ready = json.loads(self.ws.cli("task", "ready", "--json").stdout)
        self.assertEqual([t["task_id"] for t in ready["dispatch_now"]], ["T-0001"])
        self.fail("task", "start", "T-0002", "--dispatch", "d-2")  # dependency not merged

    def test_full_loop_with_review_fix_and_merge(self):
        self.fail("task", "start", "T-0001")  # dispatch id required
        self.ok("task", "start", "T-0001", "--dispatch", "d-1", "--orca-task", "o-1")
        self.fail("task", "merged", "T-0001", "--sha", SHA1)  # illegal jump
        self.ok("task", "submit", "T-0001", "--sha", SHA1)
        self.assertEqual(self.review("T-0001", "changes", SHA1, self.changes_report).returncode, 0)
        self.assertEqual(self.status("T-0001"), "CHANGES_REQUESTED")
        brief = self.ok("task", "brief", "T-0001", "--role", "fix").stdout
        self.assertIn("missing validation", brief)
        self.ok("task", "start", "T-0001")  # fix sent to same dispatch
        self.ok("task", "submit", "T-0001", "--sha", SHA2)
        self.assertEqual(self.review("T-0001", "pass", SHA1, self.pass_report).returncode, 1)  # stale SHA
        self.assertEqual(self.review("T-0001", "pass", SHA2, self.pass_report).returncode, 0)
        self.assertEqual(self.status("T-0001"), "APPROVED")
        body = self.ok("pr-body", "T-0001").stdout
        self.assertIn("TITLE: feat(backend): Task BE-CONTRACT [T-0001]", body)
        self.assertIn("- [x] It works as specified", body)
        self.assertIn("vòng 2", body)
        self.ok("task", "pr", "T-0001", "--url", "https://github.com/o/r/pull/1", "--number", "1")
        res = self.ok("task", "merged", "T-0001", "--sha", "c" * 40)
        self.assertIn("T-0002", res.stdout)
        ready = json.loads(self.ws.cli("task", "ready", "--json").stdout)
        self.assertEqual(len(ready["dispatch_now"]), 3)  # BE/FE/ADMIN in parallel (3 coders)
        events = (self.ws.repo / ".agent-team/state/events.jsonl").read_text().splitlines()
        self.assertTrue(all(json.loads(e)["correlation_id"] for e in events))
        self.assertGreaterEqual(len(events), 10)

    def test_reviewer_must_be_independent(self):
        self.ok("task", "start", "T-0001", "--dispatch", "d-1")
        self.ok("task", "submit", "T-0001", "--sha", SHA1)
        res = self.review("T-0001", "pass", SHA1, self.pass_report, model="coder-model")
        self.assertEqual(res.returncode, 1)
        self.assertIn("độc lập", res.stderr)

    def set_profile(self, fn):
        p = self.ws.repo / ".agent-team/project/profile.json"
        prof = json.loads(p.read_text())
        fn(prof)
        p.write_text(json.dumps(prof, indent=2))

    def test_model_family_helper(self):
        f = agent_team.model_family
        self.assertEqual(f("opencode-go/deepseek-v4-pro"), "deepseek")
        self.assertEqual(f("deepseek/deepseek-flash"), "deepseek")
        self.assertEqual(f("claude-sonnet-5-5"), "claude")
        self.assertEqual(f(""), "")

    def test_family_independence_mode(self):
        self.set_profile(lambda p: p["team"].update({"reviewer_must_differ_from_coder": "family"}))
        self.ok("task", "start", "T-0001", "--dispatch", "d-1")
        self.ok("task", "submit", "T-0001", "--sha", SHA1)
        res = self.review("T-0001", "pass", SHA1, self.pass_report, model="coder-v2-pro")  # same family "coder"
        self.assertEqual(res.returncode, 1)
        self.assertIn("độc lập", res.stderr)
        self.assertEqual(self.review("T-0001", "pass", SHA1, self.pass_report, model="reviewer-model").returncode, 0)

    def test_independence_none_mode_allows_same_model(self):
        def loosen(p):
            p["team"]["reviewer_must_differ_from_coder"] = "none"
            p["team"]["roles"]["reviewer"]["model"] = "coder-model"  # same model as the coder, on purpose
        self.set_profile(loosen)
        self.ok("task", "start", "T-0001", "--dispatch", "d-1")
        self.ok("task", "submit", "T-0001", "--sha", SHA1)
        self.assertEqual(self.review("T-0001", "pass", SHA1, self.pass_report, model="coder-model").returncode, 0)

    def test_profile_limits_override_framework(self):
        self.set_profile(lambda p: p.update({"limits": {"max_review_rounds": 1}}))
        self.ok("task", "start", "T-0001", "--dispatch", "d-1")
        self.ok("task", "submit", "T-0001", "--sha", SHA1)
        self.assertEqual(self.review("T-0001", "changes", SHA1, self.changes_report).returncode, 0)
        self.assertEqual(self.status("T-0001"), "BLOCKED")

    def test_task_override_of_conflict_limit(self):
        self.ok("task", "set", "T-0001", "--max-merge-conflict-rounds", "5", "--reason", "pilot")
        self.to_approved("T-0001")
        self.ok("task", "pr", "T-0001", "--url", "u", "--number", "1")
        for i in range(3):  # framework default would BLOCK on the 3rd
            self.ok("task", "conflict", "T-0001", "--note", f"c{i}")
            if i < 2:
                self.ok("task", "start", "T-0001")
                self.ok("task", "submit", "T-0001", "--sha", f"{i + 4}" * 40)
                self.assertEqual(self.review("T-0001", "pass", f"{i + 4}" * 40, self.pass_report).returncode, 0)
                self.ok("task", "pr", "T-0001", "--url", "u", "--number", "1")
        self.assertEqual(self.status("T-0001"), "MERGE_CONFLICT")

    def test_submit_rejects_failed_tests_and_can_require_evidence(self):
        self.ok("task", "start", "T-0001", "--dispatch", "d-1")
        self.fail("task", "submit", "T-0001", "--sha", SHA1, "--tests", "fail")
        self.assertEqual(self.status("T-0001"), "IN_PROGRESS")
        self.ok("task", "submit", "T-0001", "--sha", SHA1)  # evidence optional by default
        self.assertEqual(self.status("T-0001"), "REVIEW")
        self.ok("task", "set", "T-0001", "--status", "BLOCKED", "--reason", "reset for test")
        self.ok("task", "set", "T-0001", "--status", "IN_PROGRESS", "--reason", "retry")
        self.set_profile(lambda p: p["quality_gates"].update({"require_tests_on_submit": True}))
        self.fail("task", "submit", "T-0001", "--sha", SHA2)
        self.ok("task", "submit", "T-0001", "--sha", SHA2, "--ci-url", "https://ci.example/run/1")
        self.assertEqual(json.loads(self.ws.cli("task", "show", "T-0001").stdout)["submit_evidence"]["ci_url"],
                         "https://ci.example/run/1")

    def test_usage_recorded_and_reported_by_model(self):
        self.fail("task", "usage", "T-0001")  # needs at least one number
        self.ok("task", "usage", "T-0001", "--role", "coder", "--model", "coder-model",
                "--input-tokens", "1000", "--output-tokens", "200", "--cost", "0.25")
        self.ok("task", "usage", "T-0001", "--role", "reviewer", "--cost", "0.5")
        stats = json.loads(self.ws.cli("report", "--by-model", "--json").stdout)
        row = next(r for r in stats if "coder-model" in r["coder"])
        self.assertEqual((row["tokens_in"], row["tokens_out"], row["cost"], row["other_roles_cost"]), (1000, 200, 0.25, 0.5))
        self.assertIn("chi phí", self.ok("report", "--by-model").stdout)

    def test_pass_with_blocking_findings_or_failed_tests_rejected(self):
        self.ok("task", "start", "T-0001", "--dispatch", "d-1")
        self.ok("task", "submit", "T-0001", "--sha", SHA1)
        self.assertEqual(self.review("T-0001", "pass", SHA1, self.changes_report).returncode, 1)
        self.assertEqual(self.review("T-0001", "pass", SHA1, self.pass_report, tests="fail").returncode, 1)

    def test_review_round_limit_blocks(self):
        self.ok("task", "start", "T-0001", "--dispatch", "d-1")
        for i in range(3):
            sha = f"{i + 1}" * 40
            self.ok("task", "submit", "T-0001", "--sha", sha)
            self.assertEqual(self.review("T-0001", "changes", sha, self.changes_report).returncode, 0)
            if i < 2:
                self.ok("task", "start", "T-0001")
        self.assertEqual(self.status("T-0001"), "BLOCKED")
        report = self.ok("report").stdout
        self.assertIn("max_review_rounds", report)

    def test_merge_conflict_loop_and_limit(self):
        self.to_approved("T-0001")
        self.ok("task", "pr", "T-0001", "--url", "u", "--number", "1")
        self.ok("task", "conflict", "T-0001", "--note", "conflict in backend/api/contract/x.yaml")
        self.assertEqual(self.status("T-0001"), "MERGE_CONFLICT")
        brief = self.ok("task", "brief", "T-0001", "--role", "conflict").stdout
        self.assertIn("conflict in backend/api/contract/x.yaml", brief)
        self.ok("task", "start", "T-0001")
        self.ok("task", "submit", "T-0001", "--sha", SHA2)
        self.assertEqual(self.review("T-0001", "pass", SHA2, self.pass_report).returncode, 0)
        self.ok("task", "pr", "T-0001", "--url", "u", "--number", "1")
        self.ok("task", "conflict", "T-0001", "--note", "again")
        self.ok("task", "start", "T-0001")
        self.ok("task", "submit", "T-0001", "--sha", "d" * 40)
        self.assertEqual(self.review("T-0001", "pass", "d" * 40, self.pass_report).returncode, 0)
        self.ok("task", "pr", "T-0001", "--url", "u", "--number", "1")
        self.ok("task", "conflict", "T-0001", "--note", "third time")
        self.assertEqual(self.status("T-0001"), "BLOCKED")

    def test_capacity_and_path_overlap(self):
        ws = self.ws
        prof_path = ws.repo / ".agent-team/project/profile.json"
        prof = json.loads(prof_path.read_text())
        prof["team"]["max_parallel_coders"] = 1
        prof_path.write_text(json.dumps(prof))
        ws.cli("plan", "import", str(ws.write("p2.json", plan(
            task("X1", "frontend", ["frontend/src/shared/"]),
            task("X2", "frontend", ["frontend/src/shared/button/"]),
            task("X3", "admin", ["admin/src/other/"]), plan_id="P2"))))
        ready = json.loads(ws.cli("task", "ready", "--json").stdout)
        self.assertEqual(len(ready["dispatch_now"]), 1)
        prof["team"]["max_parallel_coders"] = 5
        prof_path.write_text(json.dumps(prof))
        ready = json.loads(ws.cli("task", "ready", "--json").stdout)
        ids = [t["task_id"] for t in ready["dispatch_now"]]
        reasons = {w["task_id"]: w["reason"] for w in ready["waiting"]}
        self.assertIn("T-0005", ids)
        self.assertNotIn("T-0006", ids)
        self.assertIn("chồng path", reasons["T-0006"])

    def test_briefs_have_no_unfilled_placeholders(self):
        self.to_approved("T-0001")
        for role in ("coder", "reviewer", "bug-analyzer"):
            text = self.ok("task", "brief", "T-0001", "--role", role).stdout
            self.assertNotIn("{{", text, role)
        info = json.loads(self.ok("task", "brief", "T-0001", "--role", "reviewer", "--write").stdout)
        self.assertTrue(Path(info["brief"]).exists())
        self.assertTrue(info["review_branch"].startswith("review/T-0001-r"))

    def test_single_run_per_plan(self):
        self.ok("run", "set", "--run-id", "run-1")
        self.fail("run", "set", "--run-id", "run-2")
        self.ok("run", "set", "--run-id", "run-2", "--replace")


class DesignAndRiskTests(unittest.TestCase):
    def setUp(self):
        self.ws = Workspace()
        prof_path = self.ws.repo / ".agent-team/project/profile.json"
        prof = json.loads(prof_path.read_text())
        prof["team"]["roles"]["designer"] = {"agent": "claude", "model": "designer-model"}
        prof["team"]["reviewer_by_risk"]["high"] = {"agent": "claude", "model": "strong-reviewer"}
        prof_path.write_text(json.dumps(prof))
        self.plan = plan(
            task("FE-DESIGN", "frontend", ["frontend/src/ui/"], role="designer"),
            task("FE-PAGE", "frontend", ["frontend/src/pages/"], ["FE-DESIGN"], forbidden_paths=["frontend/src/ui/"]),
            task("BE-AUTH", "backend", ["backend/src/auth/"], risk="high"))
        self.ws.cli("plan", "import", str(self.ws.write("plan.json", self.plan)))
        self.report = self.ws.write("pass.md", PASS_REPORT)

    def tearDown(self):
        self.ws.cleanup()

    def show(self, tid):
        return json.loads(self.ws.cli("task", "show", tid).stdout)

    def review(self, tid, sha, model):
        return self.ws.cli("task", "review", tid, "--verdict", "pass", "--sha", sha, "--tests", "pass", "--report", str(self.report),
                           "--reviewer-agent", "claude", "--reviewer-model", model)

    def test_role_risk_and_models_recorded(self):
        d = self.show("T-0001")
        self.assertEqual((d["role"], d["owner_approval"], d["coder"]["model"]), ("designer", True, "designer-model"))
        page = self.show("T-0003")
        self.assertEqual((page["role"], page["owner_approval"], page["coder"]["model"]), ("coder", False, "coder-model"))
        self.assertEqual(self.show("T-0002")["risk"], "high")

    def test_designer_brief_uses_designer_prompt(self):
        text = self.ws.cli("task", "brief", "T-0001", "--role", "coder").stdout
        self.assertIn("Role: designer", text)
        self.assertIn(".agent-team/prompts/designer.md", text)
        self.assertNotIn("{{", text)
        self.assertIn("Role: coder", self.ws.cli("task", "brief", "T-0003", "--role", "coder").stdout)

    def test_high_risk_requires_stronger_reviewer(self):
        self.assertEqual(self.ws.cli("task", "start", "T-0002", "--dispatch", "d-2").returncode, 0)
        self.ws.cli("task", "submit", "T-0002", "--sha", SHA1)
        res = self.review("T-0002", SHA1, "reviewer-model")
        self.assertEqual(res.returncode, 1)
        self.assertIn("strong-reviewer", res.stderr)
        self.assertEqual(self.review("T-0002", SHA1, "strong-reviewer").returncode, 0)
        info = json.loads(self.ws.cli("task", "brief", "T-0002", "--role", "reviewer", "--write").stdout)
        self.assertEqual(info["model"], "strong-reviewer")
        info = json.loads(self.ws.cli("task", "brief", "T-0001", "--role", "reviewer", "--write").stdout)
        self.assertEqual(info["model"], "reviewer-model")

    def test_owner_approval_gate_before_merge(self):
        ws = self.ws
        self.assertEqual(ws.cli("task", "start", "T-0001", "--dispatch", "d-1").returncode, 0)
        ws.cli("task", "submit", "T-0001", "--sha", SHA1)
        self.assertEqual(ws.cli("task", "approve", "T-0001", "--note", "x").returncode, 1)  # not reviewed yet
        self.assertEqual(self.review("T-0001", SHA1, "reviewer-model").returncode, 0)
        self.assertEqual(ws.cli("task", "pr", "T-0001", "--url", "u", "--number", "1").returncode, 0)
        res = ws.cli("task", "merged", "T-0001", "--sha", "c" * 40)
        self.assertEqual(res.returncode, 1)
        self.assertIn("chủ dự án duyệt", res.stderr)
        self.assertEqual(ws.cli("task", "approve", "T-0001", "--note", "Owner xem ảnh desktop/mobile, ok").returncode, 0)
        self.assertEqual(ws.cli("task", "merged", "T-0001", "--sha", "c" * 40).returncode, 0)
        events = [json.loads(l) for l in (ws.repo / ".agent-team/state/events.jsonl").read_text().splitlines()]
        self.assertTrue(any(e["type"] == "task.owner_approved" and e["actor"] == "owner" for e in events))

    def test_approval_invalidated_by_new_commit(self):
        ws = self.ws
        ws.cli("task", "start", "T-0001", "--dispatch", "d-1")
        ws.cli("task", "submit", "T-0001", "--sha", SHA1)
        self.review("T-0001", SHA1, "reviewer-model")
        ws.cli("task", "pr", "T-0001", "--url", "u", "--number", "1")
        ws.cli("task", "approve", "T-0001", "--note", "ok")
        d = self.show("T-0001")
        d["head_sha"] = SHA2  # simulate a new commit after approval
        (ws.repo / ".agent-team/state/tasks/T-0001.json").write_text(json.dumps(d))
        self.assertEqual(ws.cli("task", "merged", "T-0001", "--sha", "c" * 40).returncode, 1)

    def test_plan_check_warns_on_unset_models(self):
        prof_path = self.ws.repo / ".agent-team/project/profile.json"
        prof = json.loads(prof_path.read_text())
        prof["team"]["reviewer_by_risk"]["high"] = {"agent": "", "model": ""}
        prof["team"]["roles"]["designer"]["model"] = ""
        prof_path.write_text(json.dumps(prof))
        out = json.loads(self.ws.cli("plan", "check", str(self.ws.write("p.json", self.plan)), "--json").stdout)
        joined = " ".join(out["warnings"])
        self.assertIn("reviewer_by_risk.high", joined)
        self.assertIn("roles.designer", joined)

    def test_report_by_model(self):
        ws = self.ws
        ws.cli("task", "start", "T-0003", "--dispatch", "d-3")  # blocked by dependency -> fails, no effect
        ws.cli("task", "start", "T-0002", "--dispatch", "d-2")
        ws.cli("task", "submit", "T-0002", "--sha", SHA1)
        self.review("T-0002", SHA1, "strong-reviewer")
        stats = json.loads(ws.cli("report", "--by-model", "--json").stdout)
        by = {r["coder"]: r for r in stats}
        self.assertEqual(by["opencode/coder-model"]["tasks"], 2)
        self.assertEqual(by["opencode/coder-model"]["first_pass_rate"], 1.0)
        self.assertEqual(by["claude/designer-model"]["tasks"], 1)
        self.assertIsNone(by["claude/designer-model"]["first_pass_rate"])
        self.assertIn("opencode/coder-model", ws.cli("report", "--by-model").stdout)


class PrePushHookTests(unittest.TestCase):
    def setUp(self):
        self.ws = Workspace()
        repo = self.ws.repo
        self.remote = self.ws.tmp / "remote.git"
        git(self.ws.tmp, "init", "-q", "--bare", str(self.remote))
        git(repo, "remote", "add", "origin", str(self.remote))
        (repo / "README.md").write_text("x\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "init")
        self.assertEqual(self.ws.cli("hooks", "install").returncode, 0)

    def tearDown(self):
        self.ws.cleanup()

    def push(self, *args, env_extra=None):
        return subprocess.run(["git", "push", *args], cwd=self.ws.repo, capture_output=True, text=True,
                              env={**ENV, **(env_extra or {})})

    def test_hook_blocks_protected_and_force_pushes(self):
        repo = self.ws.repo
        self.assertNotEqual(self.push("origin", "main:dev").returncode, 0)
        self.assertEqual(self.push("origin", "main:dev", env_extra={"AGENT_TEAM_ALLOW_PROTECTED_PUSH": "1"}).returncode, 0)
        git(repo, "switch", "-q", "-c", "task/T-0001-x")
        (repo / "a.txt").write_text("1\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "feat(backend): a [T-0001]")
        self.assertEqual(self.push("-u", "origin", "task/T-0001-x").returncode, 0)
        git(repo, "commit", "-q", "--amend", "-m", "rewritten")
        res = self.push("--force", "origin", "task/T-0001-x")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("force-push", res.stderr)
        self.assertNotEqual(self.push("origin", "--delete", "task/T-0001-x").returncode, 0)


if __name__ == "__main__":
    unittest.main()
