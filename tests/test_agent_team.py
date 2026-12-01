import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "agent_team.py"

class AgentTeamCliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(CLI), *args], cwd=ROOT, capture_output=True, text=True)

    def test_validate_passes(self):
        result = self.run_cli("validate")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_context_threshold_emergency(self):
        result = self.run_cli("context-check", "--agent", "test-worker", "--used", "91", "--total", "100")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["level"], "EMERGENCY")

    def test_context_threshold_checkpoint(self):
        result = self.run_cli("context-check", "--agent", "test-worker", "--used", "78", "--total", "100")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["level"], "CHECKPOINT")

if __name__ == "__main__":
    unittest.main()
