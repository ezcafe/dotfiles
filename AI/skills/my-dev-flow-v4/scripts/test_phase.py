"""Regression checks for cross-run context, costs and revision compatibility."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import _stats
import _memory
import _evidence
from test_card_ops import card_ops as ops


class PhaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.run_dir = self.root / ".my-docs/workflow/v4/invoice"
        self.card = self.run_dir / "00-run.md"
        env = patch.dict(os.environ, XDG_STATE_HOME=str(self.root / "state"), V4_PARENT_USAGE_JSON="")
        env.start()
        self.addCleanup(env.stop)
        subprocess.run(["git", "init", "-q", self.root], check=True)
        self.source = self.root / "invoice.py"
        self.source.write_text("def total(): pass\n")
        subprocess.run(["git", "-C", self.root, "add", "invoice.py"], check=True)
        self.cmd("seed", "--slug", "invoice", "--mode", "simple", "--bind-worktree")

    def cmd(self, name, *args):
        parsed = ops.build_parser().parse_args([name, str(self.run_dir), *args])
        return parsed.func(parsed)

    def cli(self, *args):
        return json.loads(subprocess.check_output([sys.executable, "-B", ops.__file__, args[0],
                                                    self.run_dir, *args[1:]]))

    def test_incomplete_totals_and_collisions(self):
        runs = [dict(mode="simple", rows=rows, repairs=0, reviews=0, status="done") for rows in (
            [dict(stage="test-lite", input=42, usd=.1, failure_id="T1")], [],
            [dict(stage="quality", input=20, usd=.2, failure_id="T1")])]
        result = _stats.overview(runs)
        self.assertIsNone(result["input"])
        self.assertIsNone(result["usd"])
        self.assertEqual(result["observed_input"], 62)
        self.assertFalse(_stats.occurrences(runs))

    def test_memory_quality_expiration(self):
        self.assertFalse(_memory.ranked({"db": dict(note="postgres", source="schema.sql", stages=["build"])},
                                       "css layout", [], "build", []))
        self.cmd("memory", "save", "invoice", "--source", "invoice.py", "--note", "round once", "--ttl-days", "1")
        self.cmd("memory", "feedback", "invoice", "useful")
        self.assertEqual(self.cmd("memory", "list")["memory"][0]["useful"], 1)
        with patch("_memory.time.time", return_value=9999999999):
            self.assertNotIn("memory", self.cmd("brief"))
            self.assertEqual(self.cmd("memory", "audit")["expired"], ["invoice"])

    def test_auto_checks_and_scoped_history(self):
        plan = self.run_dir / "04-tasks.md"
        plan.write_text("## Vertical slices\n| ID | b | c | d | files |\n| S1 | b | c | d | invoice.py |\n"
                        "## Planned tests\n| ID | slice | name |\n| T1 | S2 | payment |\n| T2 | S1 | tax |\n")
        self.source.write_text("def total(): return 0\n")
        result = self.cmd("check-inputs", "--environment", "dev")
        self.assertEqual(result["order"][0], "T2")
        self.assertEqual(set(result["order"]), set(result["checks"]))
        original = _stats.failure_key(self.run_dir, "test-lite", "T1")
        plan.write_text(plan.read_text().replace("payment", "unrelated"))
        self.assertNotEqual(original, _stats.failure_key(self.run_dir, "test-lite", "T1"))

    def test_budget_and_idempotent_launcher(self):
        self.cli("budget", "--tokens", "100")
        for n, threshold in enumerate([50, 75, 90, 100]):
            event = dict(slug="invoice", id=str(n), model="example", metrics={"input":[50,25,15,10][n], "output":0})
            with patch.dict(os.environ, V4_PARENT_USAGE_JSON=json.dumps(event)):
                self.assertEqual(self.cli("brief")["budget"]["threshold"], threshold)
                self.assertEqual(self.cli("brief")["budget"]["observed"], threshold)
        self.assertEqual(self.cli("usage")["input"], 100)

    def test_incremental_indexes(self):
        plan = self.run_dir / "03-design.md"
        plan.write_text("## T1\n" + "detail\n"*5000)
        def read():
            return _evidence.reading_plan(self.run_dir, [plan.name], {"T1":"03-design.md#T1"}, [], 10, persist=True)
        first = read()
        with patch("_evidence.scan_lines", side_effect=AssertionError("unnecessary rescan")):
            self.assertEqual(first, read())
        self.assertIn("total", str(self.cmd("source-index", "invoice.py")))
        self.assertEqual(self.cmd("source-index", "invoice.py")["rescanned"], 0)
        self.source.write_text("def other(): pass\n")
        self.assertIn("other", str(self.cmd("source-index", "invoice.py")))
        with self.assertRaises(SystemExit):
            self.cmd("source-index", "../outside")

    def test_migration_requires_known_version_no_workers(self):
        old = "618c55439ebd2400d241d08abc92fab0c42452878800c984b3819f613ffb7c55"
        before = self.cmd("brief")["route"]
        original = self.card.read_text()
        previous = original.replace(ops.skill_revision(), old)
        self.card.write_text(previous)
        self.assertTrue(self.cmd("migrate")["compatible"])
        self.assertEqual(self.card.read_text(), previous)
        self.card.write_text(previous.replace(old, "d"*64))
        with self.assertRaises(SystemExit):
            self.cmd("migrate", "--apply", "--from-revision", "d"*64)
        self.card.write_text(previous.replace("**Pending parallel:** none", "**Pending parallel:** quality"))
        with self.assertRaises(SystemExit):
            self.cmd("migrate", "--apply", "--from-revision", old)
        self.card.write_text(previous)
        receipt = self.cmd("migrate", "--apply", "--from-revision", old)
        self.assertEqual(Path(receipt["backup"]).read_text(), previous)
        self.assertEqual(self.cmd("brief")["route"], before)

    def test_mismatched_parent_delta_never_counts(self):
        event = dict(slug="other", id="p1", model="example", metrics={"input":400})
        with patch.dict(os.environ, V4_PARENT_USAGE_JSON=json.dumps(event)):
            self.assertIn("usage_warning", self.cli("brief"))
            self.assertFalse((self.run_dir / "usage.jsonl").exists())

    def test_expired_notes_only_evicted_at_capacity(self):
        self.cmd("memory", "save", "first", "--note", "invoice unit", "--source", "invoice.py")
        path = _memory.store_path(self.root)
        sample = _memory.read_store(path)["first"]
        path.write_text(json.dumps({str(i):sample for i in range(50)}))
        with self.assertRaises(SystemExit):
            self.cmd("memory", "save", "new", "--note", "tax", "--source", "invoice.py")
        items = _memory.read_store(path)
        items["8"]["expires"] = 1
        path.write_text(json.dumps(items))
        result = self.cmd("memory", "save", "new", "--note", "tax", "--source", "invoice.py")
        self.assertEqual(result["evicted"], "8")
        self.assertEqual(len(_memory.read_store(path)), 50)

    def test_scoped_failure_matches_only_same_plan(self):
        plan = self.run_dir / "04-tasks.md"
        plan.write_text("## Planned tests\n- T1 invoice rounding\n")
        key = _stats.failure_key(self.run_dir, "test-lite", "T1")
        rows = [dict(stage="test-lite", failure_id="T1", failure_key=key)]
        self.assertEqual(_stats.occurrences([dict(rows=rows*2), dict(rows=rows)]), {key:2})
        self.assertIsNone(_stats.failure_key(self.run_dir, "test-lite", "T2"))
        self.assertNotEqual(key, _stats.failure_key(self.run_dir, "quality", "T1"))
        self.cmd("memory", "save", "fix", "--stage", "test-lite", "--failure", "T1",
                 "--source", "invoice.py", "--note", "round at the end")
        self.assertTrue(_memory.recall(self.root, "", [], None, [key]))
        plan.write_text("## Planned tests\n- T1 another behavior\n")
        self.assertFalse(_memory.recall(self.root, "", [], None, [_stats.failure_key(self.run_dir, "test-lite", "T1")]))
