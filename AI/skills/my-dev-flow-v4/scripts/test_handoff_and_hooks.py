"""Tests for CLAUDE.md discovery, HANDOFF.md pause/resume, and optional hook-guard.py."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_card_ops import card_ops, next_step

SCRIPT_DIR = Path(__file__).resolve().parent
HOOK_PATH = SCRIPT_DIR / "hook-guard.py"


def _load_hook_guard():
    spec = importlib.util.spec_from_file_location("hook_guard", HOOK_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


hook_guard = _load_hook_guard()


class HandoffAndHooksTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp.name, "V4_USAGE_JSON": "{}"})
        env.start()
        self.addCleanup(env.stop)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        for name in ("AGENTS.md", "CLAUDE.md", "CLAUDE.local.md", "docs/DESIGN_GUIDE.md", "src/app.py", "src/other.py"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"# {name}\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(self.root), "add", "."], check=True)
        self.run_dir = self.root / ".my-docs/workflow/v4/demo"
        self.cmd(
            "seed",
            "--slug", "demo",
            "--bind-worktree",
            "--mode", "simple",
            "--has", "no,no,no,no",
            "--ideation-confirmed", "Update app behavior cleanly",
        )

    def cmd(self, name, *args):
        parsed = card_ops.build_parser().parse_args([name, str(self.run_dir), *args])
        return parsed.func(parsed)

    def test_repo_map_includes_claude_and_design_guide(self):
        repo_map = (self.run_dir / "repo-map.txt").read_text(encoding="utf-8")
        self.assertIn("AGENTS.md", repo_map)
        self.assertIn("CLAUDE.md", repo_map)
        self.assertIn("CLAUDE.local.md", repo_map)
        self.assertIn("docs/DESIGN_GUIDE.md", repo_map)

    def test_handoff_snapshot_pause_and_resume(self):
        (self.run_dir / "03-design.md").write_text("Result: done\n", encoding="utf-8")
        snap = self.cmd("handoff", "--gotcha", "Check rounding edge case")
        self.assertTrue(snap["ok"])
        self.assertFalse(snap["paused"])
        self.assertEqual(snap["status"], "running")
        handoff_text = (self.run_dir / "HANDOFF.md").read_text(encoding="utf-8")
        self.assertIn("`03-design.md`: done", handoff_text)
        self.assertIn("Check rounding edge case", handoff_text)
        self.assertNotIn("--resume", handoff_text)

        paused = self.cmd("handoff", "--pause", "--reason", "quota-reset", "--gotcha", "Wait for 5h reset")
        self.assertTrue(paused["paused"])
        self.assertEqual(paused["status"], "paused")
        route_paused = next_step.evaluate(self.run_dir)
        self.assertEqual(route_paused["next"], "Stop — stay paused")
        self.assertIn("paused-wait", route_paused["blocked_by"])
        paused_text = (self.run_dir / "HANDOFF.md").read_text(encoding="utf-8")
        self.assertIn("quota-reset", paused_text)
        self.assertIn("--resume", paused_text)

        resumed = self.cmd("handoff", "--resume")
        self.assertEqual(resumed["status"], "running")
        route_resumed = next_step.evaluate(self.run_dir)
        self.assertNotEqual(route_resumed["next"], "Stop — stay paused")

    def test_handoff_rejects_conflicting_or_closed_flags(self):
        with self.assertRaises(SystemExit):
            self.cmd("handoff", "--pause", "--resume")
        card = self.run_dir / "00-run.md"
        lines = card.read_text(encoding="utf-8").splitlines()
        lines = card_ops.set_field(lines, "Status", "paused", section="## Core")
        card.write_text("\n".join(lines) + "\n", encoding="utf-8")
        snap = self.cmd("handoff")
        self.assertEqual(snap["status"], "paused")
        self.assertNotIn("--resume", (self.run_dir / "HANDOFF.md").read_text(encoding="utf-8"))
        with self.assertRaises(SystemExit):
            self.cmd("handoff", "--resume")
        lines = card_ops.set_field(lines, "Status", "done", section="## Core")
        card.write_text("\n".join(lines) + "\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.cmd("handoff", "--pause")

    def test_hook_guard_secret_and_subagent_scope(self):
        card = self.run_dir / "00-run.md"
        lines = card.read_text(encoding="utf-8").splitlines()
        lines = card_ops.set_field(lines, "Owned files", "src/app.py, tests/", section="## Core")
        card.write_text("\n".join(lines) + "\n", encoding="utf-8")

        # Secret env files (including symlinks to them) blocked for both roles; .env.example passes secret check.
        real_env = self.root / ".env"
        real_env.write_text("KEY=PLACEHOLDER\n", encoding="utf-8")
        alias = self.root / "src/app.py.link"
        alias.symlink_to(real_env)
        self.assertIsNotNone(hook_guard.check_edit(str(real_env), run_dir=self.run_dir, role="parent"))
        self.assertIsNotNone(hook_guard.check_edit(str(alias), run_dir=self.run_dir, role="parent"))
        self.assertIsNotNone(hook_guard.check_edit(str(self.root / ".env.local"), run_dir=self.run_dir, role="subagent"))
        self.assertIsNone(hook_guard.check_edit(str(self.root / ".env.example"), run_dir=self.run_dir, role="parent"))
        self.assertIn("outside Owned files", hook_guard.check_edit(str(self.root / ".env.example"), run_dir=self.run_dir, role="subagent"))

        # Parent can edit card and unrelated files.
        self.assertIsNone(hook_guard.check_edit(str(card), run_dir=self.run_dir, role="parent"))
        self.assertIsNone(hook_guard.check_edit(str(self.root / "src/other.py"), run_dir=self.run_dir, role="parent"))

        # Subagent blocked from 00-run.md and outside Owned files; allowed on artifacts and owned paths.
        self.assertIn("parent-only", hook_guard.check_edit(str(card), run_dir=self.run_dir, role="subagent"))
        self.assertIsNone(hook_guard.check_edit(str(self.run_dir / "03-design.md"), run_dir=self.run_dir, role="subagent"))
        self.assertIsNone(hook_guard.check_edit(str(self.root / "src/app.py"), run_dir=self.run_dir, role="subagent"))
        self.assertIsNone(hook_guard.check_edit(str(self.root / "tests/test_app.py"), run_dir=self.run_dir, role="subagent"))
        self.assertIn("outside Owned files", hook_guard.check_edit(str(self.root / "src/other.py"), run_dir=self.run_dir, role="subagent"))

    def test_hook_guard_cli_stdin_contract(self):
        card = self.run_dir / "00-run.md"
        lines = card.read_text(encoding="utf-8").splitlines()
        lines = card_ops.set_field(lines, "Owned files", "src/app.py", section="## Core")
        card.write_text("\n".join(lines) + "\n", encoding="utf-8")
        env = dict(os.environ, V4_RUN_DIR=str(self.run_dir), V4_HOOK_ROLE="subagent")

        ok_proc = subprocess.run(
            [sys.executable, "-B", str(HOOK_PATH)],
            input=json.dumps({"tool_input": {"file_path": str(self.root / "src/app.py")}}),
            text=True, capture_output=True, env=env,
        )
        self.assertEqual(ok_proc.returncode, 0)
        self.assertEqual(ok_proc.stdout, "")
        self.assertEqual(ok_proc.stderr, "")

        bad_proc = subprocess.run(
            [sys.executable, "-B", str(HOOK_PATH)],
            input=json.dumps({"tool_input": {"file_path": str(self.root / "src/other.py")}}),
            text=True, capture_output=True, env=env,
        )
        self.assertEqual(bad_proc.returncode, 2)
        self.assertEqual(bad_proc.stdout, "")
        self.assertEqual(len(bad_proc.stderr.strip().splitlines()), 1)

        invalid_proc = subprocess.run(
            [sys.executable, "-B", str(HOOK_PATH)],
            input="{not-json",
            text=True, capture_output=True, env=env,
        )
        self.assertEqual(invalid_proc.returncode, 0)

    def test_hook_guard_deny_patterns(self):
        # Direct helper checks for test-only tasks (src/**) and locked approved tests (tests/**/*.py).
        self.assertIn(
            "denied path pattern",
            hook_guard.check_edit(str(self.root / "src/app.py"), run_dir=self.run_dir, deny_patterns=["src/**"]),
        )
        self.assertIn(
            "denied path pattern",
            hook_guard.check_edit(str(self.root / "src/nested/mod.py"), cwd=self.root, deny_patterns=["src/**"]),
        )
        self.assertIsNone(
            hook_guard.check_edit(str(self.root / "tests/test_app.py"), cwd=self.root, deny_patterns=["src/**"]),
        )
        self.assertIn(
            "denied path pattern",
            hook_guard.check_edit(
                str(self.root / "tests/test_app.py"), cwd=self.root, deny_patterns=["tests/**/*.py"]
            ),
        )
        self.assertIsNone(
            hook_guard.check_edit(
                str(self.root / "src/app.py"), cwd=self.root, deny_patterns=["tests/**/*.py"]
            ),
        )

        # CLI env var contract (V4_DENY_PATHS) works without --role subagent.
        env = dict(os.environ, V4_RUN_DIR=str(self.run_dir), V4_DENY_PATHS="src/**,tests/approved/")
        blocked = subprocess.run(
            [sys.executable, "-B", str(HOOK_PATH)],
            input=json.dumps({"tool_input": {"file_path": str(self.root / "src/app.py")}}),
            text=True, capture_output=True, env=env,
        )
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("denied path pattern", blocked.stderr)

        allowed = subprocess.run(
            [sys.executable, "-B", str(HOOK_PATH)],
            input=json.dumps({"tool_input": {"file_path": str(self.root / "tests/test_new.py")}}),
            text=True, capture_output=True, env=env,
        )
        self.assertEqual(allowed.returncode, 0)

        # Repeatable --deny flag blocks approved test directories.
        flag_blocked = subprocess.run(
            [sys.executable, "-B", str(HOOK_PATH), "--run-dir", str(self.run_dir), "--deny", "tests/approved/"],
            input=json.dumps({"tool_input": {"file_path": str(self.root / "tests/approved/test_order.py")}}),
            text=True, capture_output=True,
        )
        self.assertEqual(flag_blocked.returncode, 2)
        self.assertIn("denied path pattern", flag_blocked.stderr)

        # Without --run-dir, invoking from a subdirectory still resolves deny patterns from the Git root.
        subdir = self.root / "docs"
        subdir_blocked = subprocess.run(
            [sys.executable, "-B", str(HOOK_PATH), "--deny", "src/**"],
            input=json.dumps({"tool_input": {"file_path": str(self.root / "src/app.py")}}),
            text=True, capture_output=True, cwd=str(subdir),
        )
        self.assertEqual(subdir_blocked.returncode, 2)
        self.assertIn("denied path pattern", subdir_blocked.stderr)

        # Invoking from outside the repo on an absolute repo path still applies --deny.
        with tempfile.TemporaryDirectory() as outside:
            outside_blocked = subprocess.run(
                [sys.executable, "-B", str(HOOK_PATH), "--deny", "src/**"],
                input=json.dumps({"tool_input": {"file_path": str(self.root / "src/app.py")}}),
                text=True, capture_output=True, cwd=outside,
            )
            self.assertEqual(outside_blocked.returncode, 2)
            self.assertIn("denied path pattern", outside_blocked.stderr)

        # Symlink inside an allowed directory pointing into a denied directory is blocked.
        sneaky_link = self.root / "tests/link_to_app.py"
        sneaky_link.parent.mkdir(parents=True, exist_ok=True)
        sneaky_link.symlink_to(self.root / "src/app.py")
        self.assertIn(
            "denied path pattern",
            hook_guard.check_edit(str(sneaky_link), cwd=self.root, deny_patterns=["src/**"]),
        )


if __name__ == "__main__":
    unittest.main()
