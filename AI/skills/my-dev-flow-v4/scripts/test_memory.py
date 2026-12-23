"""Project memory integration through real bound run cards."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_card_ops import card_ops


class MemoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.state = self.base / "state"
        env = patch.dict(os.environ, XDG_STATE_HOME=str(self.state))
        env.start()
        self.addCleanup(env.stop)
        self.root = self.repo("first")
        self.run1 = self.root / "runs/one"
        self.seed(self.run1)

    def repo(self, name):
        root = self.base / name
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        (root / "Makefile").write_text("check:\n")
        subprocess.run(["git", "-C", str(root), "add", "Makefile"], check=True)
        return root

    def cmd(self, command, run, *args):
        parsed = card_ops.build_parser().parse_args([command, str(run), *args])
        return parsed.func(parsed)

    def seed(self, run):
        return self.cmd("seed", run, "--slug", run.name, "--bind-worktree", "--mode", "simple")

    def save(self, key="checks", note="make check runs tests", source="Makefile"):
        return self.cmd("memory", self.run1, "save", key, "--tag", "two", "--tag", "linked", "--tag", "one", "--note", note, "--source", source)

    def test_cross_run_recall_update_staleness_and_forget(self):
        original = (self.run1 / "00-run.md").read_bytes()
        self.save()
        second = self.root / "runs/two"
        result = self.seed(second)
        self.assertIn("make check runs tests", card_ops.format_compact(result))
        self.assertEqual(result["memory"][0]["run"], "one")
        self.assertNotIn("memory", self.seed(self.repo("other") / "runs/three"))
        self.save(note="updated")
        self.assertEqual([n["note"] for n in self.cmd("brief", second)["memory"]], ["updated"])
        (self.root / "Makefile").write_text("changed")
        self.assertNotIn("memory", self.cmd("brief", second))
        self.assertTrue(self.cmd("memory", second, "list")["memory"][0]["stale"])
        self.cmd("memory", second, "forget", "checks")
        self.assertEqual(self.cmd("memory", self.run1, "list")["memory"], [])
        self.assertEqual(original, (self.run1 / "00-run.md").read_bytes())

    def test_linked_worktree_and_missing_source(self):
        self.save()
        linked = self.base / "linked"
        git = ["git", "-C", str(self.root), "-c", "user.name=Test", "-c", "user.email=test@example.org",
               "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
        subprocess.run([*git, "commit", "-qm", "fixture"], check=True)
        subprocess.run([*git, "worktree", "add", "-q", "--detach", str(linked)], check=True)
        run = linked / "runs/linked"
        self.assertEqual(self.seed(run)["memory"][0]["key"], "checks")
        (linked / "Makefile").unlink()
        self.assertNotIn("memory", self.cmd("brief", run))
        self.assertIn("memory", self.cmd("brief", self.run1))

    def test_invalid_input_and_corruption(self):
        for args in [dict(source="../Makefile"), dict(source="runs/one/00-run.md"),
                     dict(note="two\nlines"), dict(key="bad key"), dict(note="x"*241)]:
            with self.assertRaises(SystemExit):
                self.save(**args)
        self.save()
        file, = self.state.rglob("*.json")
        file.write_text("{")
        self.assertIn("memory_warning", self.cmd("brief", self.run1))
        with self.assertRaises(SystemExit):
            self.save()
        self.assertEqual(file.read_text(), "{")

    def test_concurrent_writers_and_recall_limit(self):
        runs = [self.root / f"runs/r{i}" for i in range(6)]
        for run in runs:
            self.seed(run)
        writers = [subprocess.Popen([sys.executable, "-B", card_ops.__file__, "memory", str(run),
                                     "save", run.name, "--tag", "one", "--note", "check target " + run.name, "--source", "Makefile"],
                                    stdout=subprocess.DEVNULL) for run in runs]
        self.assertEqual([p.wait() for p in writers], [0]*6)
        self.assertEqual(len(self.cmd("memory", self.run1, "list")["memory"]), 6)
        self.assertEqual(len(self.cmd("brief", self.run1)["memory"]), 3)

    def test_scoped_recall_and_consolidation(self):
        for key in ["backend", "frontend", "duplicate"]:
            self.cmd("memory", self.run1, "save", key, "--source", "Makefile",
                     "--note", "unit checks" if key != "backend" else "db checks",
                     "--tag", "db" if key == "backend" else "invoice", "--stage", "build",
                     "--path", "src/" + key + "/*")
        self.assertNotIn("memory", self.cmd("brief", self.run1))
        hints = self.cmd("brief", self.run1, "--query", "invoice")
        self.assertEqual(len(hints["memory"]), 1)
        self.assertNotIn("memory", self.cmd("brief", self.run1, "--query", "invoice",
                                            "--seen-memory", hints["memory_id"]))
        self.assertIn(["duplicate", "frontend"], self.cmd("memory", self.run1, "audit")["duplicates"])
        self.assertEqual(self.cmd("brief", self.run1, "--changed", "src/backend/a")["memory"][0]["key"], "backend")

    def test_merge_requires_identical_verified_notes(self):
        self.save("one")
        self.save("two", note="different")
        with self.assertRaises(SystemExit):
            self.cmd("memory", self.run1, "consolidate", "one", "two")
        self.save("two")
        self.cmd("memory", self.run1, "consolidate", "one", "two")
        self.assertEqual([r["key"] for r in self.cmd("memory", self.run1, "list")["memory"]], ["one"])

    def test_failure_match_does_not_leak_unrelated_numeric_keys(self):
        from _memory import ranked
        base = {"note": "recheck fixture", "source": "Makefile"}
        rows = {"db.1":base, "fix":dict(base, failures=["T1"])}
        self.assertEqual(ranked(rows, "export-1", [], "test-lite", ["T1"]), ["fix"])
