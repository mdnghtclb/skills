"""Tests for skills/build/hooks/verify-gate.py. Run: python3 -m unittest discover tests

The script under test can be swapped with VERIFY_GATE=<path> (used to prove the tests fail
against a broken copy).
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(os.environ.get("VERIFY_GATE") or
              Path(__file__).resolve().parents[1] / "skills/build/hooks/verify-gate.py")

PLAN = """---
status: {status}
---
# Thing
## Tasks
- [{t1}] 1. first task — check: x — proved red: yes
- [ ] 2. second task — check: y — proved red: yes

## Verify
- [{v}] All checks re-run from clean
## Questions
"""


class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        (self.root / ".scratch/build/thing").mkdir(parents=True)
        self.plan = ".scratch/build/thing/PLAN.md"

    def tearDown(self):
        self.tmp.cleanup()

    def write_plan(self, status, t1=" ", v=" ", all_tasks_done=False):
        text = PLAN.format(status=status, t1=t1, v=v)
        if all_tasks_done:
            text = text.replace("- [ ] 2.", "- [x] 2.")
        (self.root / self.plan).write_text(text)

    def run_cli(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd or self.root,
                              capture_output=True, text=True, env={"PATH": os.environ["PATH"]})

    def stop(self, session="S1", cwd=None, active=False):
        data = {"session_id": session, "cwd": str(cwd or self.root), "stop_hook_active": active}
        r = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(data),
                           capture_output=True, text=True, env={"PATH": os.environ["PATH"]})
        return json.loads(r.stdout) if r.stdout.strip() else None

    # --- the Stop hook ---
    def test_no_marker_does_nothing(self):
        self.write_plan("implementing")
        self.assertIsNone(self.stop())

    def test_blocks_open_task_for_its_session(self):
        self.write_plan("implementing")
        self.run_cli("--start", self.plan, "S1")
        out = self.stop("S1")
        self.assertEqual(out["decision"], "block")
        self.assertIn("first task", out["reason"])

    def test_other_session_is_never_blocked(self):
        self.write_plan("implementing")
        self.run_cli("--start", self.plan, "S1")
        self.assertIsNone(self.stop("S2"))

    def test_second_stop_in_a_row_passes(self):
        self.write_plan("implementing")
        self.run_cli("--start", self.plan, "S1")
        self.assertIsNone(self.stop("S1", active=True))

    def test_verify_boxes_do_not_gate_implementing(self):
        self.write_plan("implementing", t1="x", all_tasks_done=True)
        self.run_cli("--start", self.plan, "S1")
        self.assertIsNone(self.stop("S1"))

    def test_verifying_blocks_on_open_box(self):
        self.write_plan("verifying", t1="x", all_tasks_done=True)
        self.run_cli("--start", self.plan, "S1")
        out = self.stop("S1")
        self.assertEqual(out["decision"], "block")
        self.assertIn("All checks re-run", out["reason"])

    def test_done_plan_passes(self):
        self.write_plan("done")
        self.run_cli("--start", self.plan, "S1")
        self.assertIsNone(self.stop("S1"))

    def test_found_from_a_sub_folder(self):
        self.write_plan("implementing")
        self.run_cli("--start", self.plan, "S1")
        sub = self.root / "app/src"
        sub.mkdir(parents=True)
        self.assertEqual(self.stop("S1", cwd=sub)["decision"], "block")

    # --- the marker commands ---
    def test_start_needs_an_existing_plan(self):
        r = self.run_cli("--start", ".scratch/build/nope/PLAN.md", "S1")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.root / ".scratch/build/ACTIVE").exists())

    def test_start_needs_a_session_id(self):
        self.write_plan("implementing")
        r = self.run_cli("--start", self.plan)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("No session id", r.stderr)

    def test_unsubstituted_id_is_refused(self):
        self.write_plan("implementing")
        r = self.run_cli("--start", self.plan, "${CLAUDE_SESSION_ID}")
        self.assertNotEqual(r.returncode, 0)

    def test_start_refuses_a_second_open_build(self):
        self.write_plan("implementing")
        self.run_cli("--start", self.plan, "S1")
        other = ".scratch/build/other/PLAN.md"
        (self.root / ".scratch/build/other").mkdir()
        (self.root / other).write_text("---\nstatus: planning\n---\n")
        r = self.run_cli("--start", other, "S2")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("still open", r.stderr)

    def test_stop_removes_own_marker_only(self):
        self.write_plan("implementing")
        self.run_cli("--start", self.plan, "S1")
        self.assertNotEqual(self.run_cli("--stop", "S2").returncode, 0)
        self.assertTrue((self.root / ".scratch/build/ACTIVE").exists())
        self.assertEqual(self.run_cli("--stop", "S1").returncode, 0)
        self.assertFalse((self.root / ".scratch/build/ACTIVE").exists())


if __name__ == "__main__":
    unittest.main()
