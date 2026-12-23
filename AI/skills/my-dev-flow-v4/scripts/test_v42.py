"""4.2 integration tests with isolated repositories and recorded launcher events."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_card_ops import card_ops as ops, CardOpsTests as _Fixtures
from _card_lib import parse_card

inventory = _Fixtures.model_inventory
del _Fixtures


class MicroTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.run_dir = self.root / ".my-docs/workflow/v4/copy"
        env = patch.dict(os.environ, XDG_STATE_HOME=tmp.name, XDG_CONFIG_HOME=tmp.name,
                         V4_USAGE_JSON="{}", V4_PARENT_USAGE_JSON="")
        env.start()
        self.addCleanup(env.stop)
        self.handoff_bytes = 0
        self.doc = self.root / "README.md"
        self.doc.write_text("Read teh guide.\n")
        self.git("init", "-q")
        self.git("add", "README.md")
        self.git("commit", "-qm", "fixture")
        self.inv = self.root / "inventory.json"
        self.inv.write_text(json.dumps(inventory()))

    def git(self, *args):
        subprocess.run(["git", "-C", self.root, "-c", "user.name=Test", "-c", "user.email=test@example.org",
                        "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args], check=True)

    def cmd(self, name, *args):
        parsed = ops.build_parser().parse_args([name, str(self.run_dir), *args])
        return parsed.func(parsed)

    def cli(self, name, *args):
        return json.loads(subprocess.check_output([sys.executable, "-B", ops.__file__, name, self.run_dir, *args]))

    def seed(self, mode="micro", flags="no,no,no,no", file="README.md"):
        return self.cmd("seed", "--mode", mode, "--slug", "copy", "--bind-worktree", "--has", flags,
                        "--ideation-confirmed", "Fix teh to the in README", "--file", file,
                        "--before", "teh", "--after", "the", "--author-family", "gpt")

    def fields(self):
        return parse_card((self.run_dir / "00-run.md").read_text())[0]

    def test_risky_auto_and_ambiguous_text(self):
        self.assertEqual(self.seed("auto", "no,no,no,yes")["mode"], "full")
        self.assertFalse((self.run_dir / "03-design.md").exists())

    def test_non_unique_promotes_before_planning(self):
        self.doc.write_text("teh teh\n")
        self.assertEqual(self.seed()["mode"], "simple")
        self.assertEqual(self.fields()["review profile"], "lite")

    def test_code_and_untracked_cannot_take_shortcut(self):
        (self.root / "app.py").write_text("teh = 1")
        self.git("add", "app.py")
        self.assertEqual(self.seed(file="app.py")["mode"], "simple")

    def test_has_change_revokes_micro(self):
        self.seed()
        self.cmd("has-flip", "--api", "yes")
        self.assertEqual(self.fields()["mode"], "full")
        self.assertEqual(self.fields()["review profile"], "full")
        self.assertIn("design-stale", self.fields()["stale flags"])

    def start(self, stage, *args):
        handoff = self.cmd("prepare", "--next", stage, *args)
        attempt = handoff["assignment"]["attempt"]
        self.handoff_bytes += len(ops.format_compact(handoff).encode())
        config = handoff["launch"]
        self.cmd("bind-and-record", "--attempt", attempt, "--stage", stage, "--worker", stage,
                 "--runtime", config["runtime"], "--model", config["model"], "--effort", config["effort"],
                 "--family", "gpt" if stage in {"build", "design-phase"} else "gemini")
        return attempt, handoff["snapshot"]

    def review(self, micro=True):
        if micro:
            self.assertEqual(self.seed("auto")["mode"], "micro")
        else:
            self.cmd("seed", "--slug", "copy", "--mode", "simple", "--bind-worktree", "--profile", "skip-review",
                     "--has", "no,no,no,no", "--ideation-confirmed", "Fix teh to the in README")
        self.assertEqual(self.fields()["review profile"], "skip-review")
        self.cmd("model-plan", "--inventory", str(self.inv))
        if not micro:
            design, _ = self.start("design-phase")
            for name, result in (("02-analysis.md", "done"), ("02b-grill.md", "frontier-empty"),
                                 ("03-design.md", "done")):
                (self.run_dir / name).write_text(f"**Result:** {result}\n**Confidence:** high\n")
            (self.run_dir / "04-tasks.md").write_text(
                "## Vertical slices\n| Slice | Goal | Seam | Mocks | Files | Order | Evidence |\n"
                "| S1 | Copy | Docs | none | README.md | none | Inspect text |\n")
            self.cmd("settle-and-route", "--stage", "design-phase", "--model-attempt", design,
                     "--model-worker", "design-phase")
        self.assertEqual(self.cmd("brief")["route"]["next"], "design-verify-phase")
        stage = "design-verify-phase"
        attempt, snapshot = self.start(stage)
        (self.run_dir / "03a-design-review-log.md").write_text("**Result:** clean\n")
        result = self.cmd("settle-and-route", "--stage", stage, "--review-dispatch", attempt,
                          "--review-inputs", snapshot["review_inputs"], "--model-worker", stage)
        self.assertEqual(result["route"]["next"], "gate-b")
        self.cmd("gate-b", "--tier", "auto")

    def test_scope_expansion_requires_fresh_design(self):
        self.review()
        with self.assertRaisesRegex(SystemExit, "upgraded"):
            self.cmd("prepare", "--next", "build", "--owned", "README.md,app.py")
        self.assertEqual(self.fields()["mode"], "full")
        self.assertEqual(self.fields()["gate b approved"], "none")

    def test_closed_loop_and_retro(self):
        self.complete(True)

    def test_simple_comparison(self):
        self.complete(False)

    def complete(self, micro):
        self.review(micro)
        attempt, _ = self.start("build", "--owned", "README.md")
        finish = ["--stage", "build", "--writer-attempt", attempt, "--writer-worker", "build", "--result", "pass"]
        if micro:
            self.doc.write_text("Unexpected change\n")
            with self.assertRaisesRegex(SystemExit, "micro"):
                self.cmd("settle-and-route", *finish, "--revision", self.cmd("revision")["revision"])
        self.doc.write_text("Read the guide.\n")
        revision = self.cmd("revision")["revision"]
        self.cmd("settle-and-route", *finish, "--revision", revision)
        with self.assertRaises(SystemExit):
            self.cmd("finish-local")
        self.cmd("lens-plan", "--auto")
        smoke, _ = self.start("smoke")
        updated = self.fields()["last verify-pass at"]
        check = self.cmd("check-inputs", "--environment", "local")["checks"]["S1"]
        (self.run_dir / "06-test-log.md").write_text(
            f"**Result:** smoke-pass\n**Smoke source:** Smoke-Task\n**Smoke updated:** {updated}\n"
            f"**Smoke revision:** {revision}\n## Acceptance evidence\n| Case | other |\n"
            f"| S1 | yes | inspect | N/A | PASS expected copy | README.md | local | {revision} | diff | {check} |\n")
        self.cmd("settle-and-route", "--stage", "smoke", "--dispatch-id", smoke, "--dispatch-worker", "smoke")
        self.cmd("note", "--token", "smoke-pass", "--evidence", "Smoke matched README")
        self.cli("finish-local")
        report = json.loads((self.run_dir / "retrospective.json").read_text())
        self.assertEqual(report["workers"], 3 if micro else 4)
        self.assertEqual(report["mode"], "micro" if micro else "simple")
        self.assertFalse(report["coverage"]["complete"])
        self.assertNotIn("Read the guide", str(report))
        self.assertEqual(self.cli("retro")["report"], report)
        return report

    def test_event_ingestion_and_replay(self):
        self.seed("simple")
        event = dict(slug="copy", id="parent-1", model="gpt", metrics=dict(input=100, cached=40, output=8))
        events = self.run_dir / "launcher-usage.jsonl"
        events.write_text(json.dumps(event) + "\n")
        self.cli("brief")
        self.cli("brief")
        self.assertEqual(self.cli("usage")["uncached"], 60)
        events.write_text(json.dumps(dict(event, metrics={"input":200})) + "\n")
        self.assertIn("usage_warning", self.cli("brief"))
        self.assertEqual(self.cli("usage")["input"], 100)

    def test_worker_feed_and_coverage(self):
        self.complete(True)
        events = [dict(slug="copy", model="parent", id="turn-1", metrics=dict(input=50, output=20))]
        for key, meta in json.loads(self.fields()["worker models"]).items():
            attempt, stage = key.split("/")
            events.append(dict(slug="copy", model=meta["model"], id=attempt, stage=stage,
                               metrics=dict(input=10, output=4)))
        path = self.run_dir / "launcher-usage.jsonl"
        path.write_text("".join(json.dumps(e)+"\n" for e in events))
        report = self.cli("retro")["report"]
        self.assertTrue(report["coverage"]["complete"])
        self.assertEqual(report["coverage"]["measured_workers"], 3)
        self.assertEqual(self.cli("usage")["input"], 80)
        self.assertEqual(self.cli("retro")["report"], report)
        path.write_text(json.dumps(dict(events[-1], model="unmatched"))+"\n")
        self.assertIn("usage_warning", self.cli("brief"))
        self.assertEqual(self.cli("usage")["input"], 80)

    def test_completion_survives_corrupt_telemetry(self):
        self.seed()
        (self.run_dir / "usage.jsonl").write_text("broken")
        outcome = self.cli("finish", "--stage", "step-0", "--status", "stopped")
        self.assertIn("retro_warning", outcome)
        self.assertEqual(self.fields()["status"], "stopped")
