"""Offline checks for model configuration, compact context and metering."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from _evidence import evidence_hints, reading_plan
from _models import inventory_rows, launch_config, select_plan
from _policy import load_policy, model_preferences
from _usage import record, totals
from test_card_ops import card_ops, next_step


class EfficiencyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp.name, "V4_USAGE_JSON": "{}"})
        env.start()
        self.addCleanup(env.stop)
        self.run_dir = self.root / ".my-docs/workflow/v4/test"
        self.config = self.root / "my-dev-flow-v4"
        self.config.mkdir()

    def cmd(self, name, *args):
        parsed = card_ops.build_parser().parse_args([name, str(self.run_dir.parent if name == "stats" else self.run_dir), *args])
        return parsed.func(parsed)

    def catalog(self):
        return [dict(runtime="local", model=name, family="gpt", efforts=["low", "medium", "high"],
                     capabilities=["design", "design-review", "code", "code-review", "merge"])
                for name in ("gpt-5.6-luna", "gpt-6-luna", "gpt-6.2-sol", "gpt-6.3-astra")]

    def setup_run(self, mode="simple"):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        (self.root / "package.json").write_text("{}")
        subprocess.run(["git", "-C", str(self.root), "add", "package.json"], check=True)
        self.cmd("seed", "--slug", "test", "--bind-worktree", "--mode", mode, "--has", "no,no,no,no",
                 "--ideation-confirmed", "Adjust invoice rounding")
        inventory = self.catalog() + [dict(self.catalog()[0], model="gemini-pro", family="gemini",
                                           capabilities=["design-review", "code-review"])]
        inventory[0]["secret"] = "omitted"
        path = self.root / "inventory.json"
        path.write_text(json.dumps(inventory))
        return self.cmd("model-plan", "--inventory", str(path))["plan"]

    def test_defaults_and_local_preferences(self):
        self.assertEqual(model_preferences(), {})
        (self.config / "models.json").write_text(json.dumps({
            "gpt-6.3-astra": {"tier": "advanced", "priority": 10},
            "gpt-6.2-sol": {"tier": "standard", "priority": 10},
            "gpt-6-luna": {"tier": "economy", "priority": 10},
            "gpt-5.6-luna": {"tier": "economy", "priority": 500},
        }))
        rows = inventory_rows(self.catalog())
        fields = {"mode": "simple"}
        plan = select_plan(rows, fields, allow_fallback=True, policy="balanced")
        self.assertEqual(plan, select_plan(rows[::-1], fields, allow_fallback=True, policy="balanced"))
        fields["model plan"] = json.dumps(plan)
        for stage in ("design-phase", "build"):
            self.assertEqual(launch_config(stage, fields)["model"], "gpt-6.2-sol")
        self.assertEqual(launch_config("fix-tests", fields)["model"], "gpt-6-luna")
        # Balanced same-family reviewer must differ from all author models (including economy fix-tests).
        self.assertEqual(launch_config("smoke", fields)["model"], "gpt-5.6-luna")
        self.assertEqual(launch_config("code-review-phase", fields)["model"], "gpt-6.3-astra")
        (self.config / "models.json").write_text('{"gpt-6.2-sol":{"priority":1}}')
        self.assertEqual(inventory_rows(self.catalog())[2]["priority"], 1)
        (self.config / "models.json").write_text('{"gpt-6.2-sol":{"capabilities":["review"]}}')
        with self.assertRaises(ValueError):
            model_preferences()

    def test_invalid_user_policy(self):
        for value in ({"stages": {"unknown": ["standard", "medium"]}},
                      {"default": ["wrong", "medium"]}, {"default": ["standard", "wrong"]},
                      {"initial_evidence_tokens": {"build": False}}, {"initial_evidence_tokens": {"build": -1}}):
            (self.config / "preferences.json").write_text(json.dumps(value))
            with self.assertRaises(ValueError):
                load_policy(set(card_ops.PROMPT_INPUTS) | {"lens-security"})

    def test_evidence_by_origin_and_ranges(self):
        files = ["04-tasks.md", "05-review-log.md", "06-test-log.md"]
        for name, body in zip(files + ["05-lens-db.md"], ["", "R1", "T1", "D1"]):
            (self.root / name).write_text("intro\n" * 100 + body + "\n" + "x" * 1000)
        hints = evidence_hints(self.root, "code-review-phase", files, {},
                               {"quality": {"id": "R1"}, "test-lite": {"id": "T1"}})
        self.assertEqual(hints, {"R1": "05-review-log.md#R1", "T1": "06-test-log.md#T1"})
        lens = evidence_hints(self.root, "fix-review", files, {}, {"lens-db": {"id": "D1"}})
        self.assertEqual(lens["D1"], "05-lens-db.md#D1")
        reading = reading_plan(self.root, files, hints, [], 100)
        self.assertLessEqual(reading["bytes"], 400)
        self.assertEqual(reading["ranges"][0]["start"], 101)

    def test_inventory_reuse_and_compact_check(self):
        plan = self.setup_run()
        self.assertEqual(self.cmd("model-plan", "--reuse-inventory")["plan"], plan)
        self.assertNotIn("secret", (self.run_dir / ".launcher-inventory.json").read_text())
        self.assertIn("package.json", (self.run_dir / "repo-map.txt").read_text())
        self.assertEqual(self.cmd("brief", "--refresh")["route"]["next"], "design-phase")
        for status in (0, 7):
            result = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("compact-check.py")),
                                     str(self.run_dir), "--", sys.executable, "-c",
                                     f"print('x'*20000);raise SystemExit({status})"], capture_output=True)
            self.assertEqual(result.returncode, status)
            self.assertLess(len(result.stdout), 2300)
            self.assertEqual(b"xxxx" in result.stdout, bool(status))

    def test_guarded_gate_bundle(self):
        self.setup_run("full")
        handoff = self.cmd("prepare", "--next", "gate-a")
        self.assertEqual(handoff["bundle"], ["gate-a", "skim", "analyze"])
        self.assertEqual(set(handoff["launch"]), {"runtime", "model", "effort"})
        self.assertEqual(handoff["launch"]["effort"], "medium")
        attempt = handoff["assignment"]["attempt"]
        self.cmd("dispatch", "--bind", attempt, "--worker", "worker")
        self.cmd("worker-model", "--stage", "gate-a", "--attempt", attempt, "--worker", "worker",
                 "--runtime", "local", "--model", handoff["launch"]["model"], "--family", "gpt", "--effort", "medium")
        (self.run_dir / "01a-gate-a.md").write_text("**Result:** escalate\n")
        finish = ["finish", "--stage", "gate-a", "--model-attempt", attempt, "--model-worker", "worker"]
        with self.assertRaisesRegex(SystemExit, "Pause"):
            self.cmd(*finish)
        (self.run_dir / "02-skim.md").write_text("**Result:** done\n")
        with self.assertRaisesRegex(SystemExit, "unpaid"):
            self.cmd(*finish, "--status", "paused")
        (self.run_dir / "01a-gate-a.md").write_text("**Result:** ok\n")
        (self.run_dir / "02-analysis.md").write_text("**Result:** done\n")
        self.cmd(*finish)
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "grill")
        self.assertIsNone(self.cmd("usage")["uncached"])

    def test_usage_at_settlement_and_cost(self):
        rates = {"input": 2, "cached": 1, "output": 5}
        (self.config / "models.json").write_text(json.dumps({"gpt-6.2-sol": {"priority": 10, "usd_per_million": rates}}))
        self.setup_run()
        attempt = self.cmd("prepare", "--next", "design-phase")["assignment"]["attempt"]
        self.cmd("dispatch", "--bind", attempt, "--worker", "planner")
        self.cmd("worker-model", "--stage", "design-phase", "--attempt", attempt, "--worker", "planner",
                 "--runtime", "local", "--model", "gpt-6.2-sol", "--family", "gpt", "--effort", "medium")
        metrics = {f"{attempt}/design-phase": {"input": 100, "cached": 40, "output": 8}}
        with patch.dict(os.environ, {"V4_USAGE_JSON": json.dumps(metrics)}):
            self.cmd("dispatch", "--retry", attempt, "--evidence", "worker stopped")
        report = self.cmd("usage", "--group-by", "stage", "--group-by", "model")
        self.assertEqual(report["uncached"], 60)
        self.assertAlmostEqual(report["by_model"]["gpt-6.2-sol"]["usd"], 0.0002)
        self.assertEqual(report["by_stage"]["design-phase"]["attempts"], 1)
        self.assertIsNone(totals([{"input": 2}, {}])["input"])

    def test_combined_commands_and_parent_usage(self):
        self.setup_run()
        data = self.cmd("prepare", "--next", "design-phase")
        self.assertEqual(data["initial_evidence_tokens"], 1500)
        attempt = data["assignment"]["attempt"]
        params = ["--stage", "design-phase", "--attempt", attempt, "--worker", "w",
                  "--runtime", "local", "--model", data["launch"]["model"], "--family", "gpt", "--effort", "medium"]
        self.cmd("bind-and-record", *params)
        self.cmd("settle-and-route", "--stage", "design-phase", "--model-attempt", attempt, "--model-worker", "w")
        self.cmd("usage", "--parent", "p1", "--model", "local", "--input", "90", "--cached", "30")
        report = self.cmd("stats", "--group-by", "stage", "--compare", "simple", "full")
        self.assertEqual(report["by_stage"]["parent"]["uncached"], 60)
        self.assertEqual(report["by_mode"]["simple"]["runs"], 1)

    def test_history_tiebreak_and_checks(self):
        from _stats import prioritize
        pool = inventory_rows([dict(row, tier="standard", priority=1) for row in self.catalog()[:2]])
        fields = {"mode":"simple"}
        base = select_plan(pool, fields, allow_fallback=True)
        other = next(row["model"] for row in pool if row["model"] != base["code"]["model"])
        learned = select_plan(pool, fields, allow_fallback=True, history={("build", other): 1})
        self.assertEqual(learned["code"]["model"], other)
        self.assertEqual(prioritize(["S1", "S2", "T1"], {"S2"}, {"T1": 3}), ["T1", "S2", "S1"])

    def test_stats_recurrence_and_missing_data(self):
        self.setup_run()
        self.cmd("usage", "--parent", "p", "--model", "local", "--input", "50")
        for i in range(2):
            folder = self.run_dir.parent / ("prior" + str(i))
            folder.mkdir()
            card = (self.run_dir / "00-run.md").read_text().replace("**Status:** running", "**Status:** done")
            (folder / "00-run.md").write_text(card)
            (folder / "usage.jsonl").write_text(json.dumps(dict(attempt="x", stage="test-lite",
                model="m", failure_id="T1", failure_key="test-lite/T1@abc", outcome="settled", elapsed_ms=20))+"\n")
        report = self.cmd("stats", "--bottlenecks")
        self.assertEqual(report["recurring"], {"test-lite/T1@abc": 2})
        self.assertIsNone(report["input"])
        self.assertEqual(report["bottlenecks"][0]["stage"], "test-lite")

    def test_index_invalidation_and_bad_cache(self):
        evidence = self.root / "03-design.md"
        evidence.write_text("other\n## T2\n")
        def start():
            return reading_plan(self.root, [evidence.name], {"T2":"03-design.md#T2"}, [], 100,
                                persist=True)["ranges"][0]["start"]
        self.assertEqual(start(), 2)
        index = self.root / ".evidence-index.json"
        original = index.read_bytes()
        self.assertEqual(start(), 2)
        evidence.write_text("## T2\nother\n")
        self.assertEqual(start(), 1)
        self.assertNotEqual(index.read_bytes(), original)
        index.write_text("invalid")
        self.assertEqual(start(), 1)

    def test_revision_once_per_command_and_fresh_between(self):
        import _card_lib as lib
        self.setup_run()
        with patch.object(lib, "_skill_revision", wraps=lib._skill_revision) as revision:
            with lib.command_scope():
                self.cmd("prepare", "--next", "design-phase")
                self.assertEqual(revision.call_count, 1)
            with lib.command_scope():
                self.cmd("brief")
                self.assertEqual(revision.call_count, 2)

    def test_order_preserves_required_check_set(self):
        self.setup_run()
        (self.run_dir / "04-tasks.md").write_text(
            "## Vertical slices\n| ID | 2 | 3 | 4 | Files |\n| S1 | b | c | d | a.py |\n"
            "| S2 | b | c | d | b.py |\n## Planned tests\n| ID | Slice |\n| T1 | S1 |\n| T2 | S2 |\n")
        result = self.cmd("check-inputs", "--environment", "dev", "--changed", "b.py", "--history")
        self.assertEqual(result["order"], ["T2", "S2", "T1", "S1"])
        self.assertEqual(set(result["order"]), set(result["checks"]))

    def test_history_requires_repeated_comparable_runs(self):
        from _stats import history_scores, summary
        row = dict(stage="build", model="m", outcome="settled", evidence_tokens=1101)
        run = dict(status="done", mode="simple", rows=[row])
        self.assertFalse(history_scores([run]*2, "simple"))
        self.assertFalse(history_scores([run]*4, "full"))
        self.assertGreater(history_scores([run]*3, "simple")["build", "m"], .5)
        self.assertEqual(summary([row]*5)["suggested_initial_tokens"], 1200)

    def test_dashboard_identifies_repeat_on_same_inputs_only(self):
        self.setup_run()
        row = "| T1 | yes | cmd | red | PASS ok | unit | dev | rev | ref | digest |\n"
        (self.run_dir / "06-test-log.md").write_text(
            "## Acceptance evidence\n| ID | fields |\n" + row*2 + row.replace("dev", "ci"))
        report = self.cmd("stats", "--dashboard")
        self.assertEqual(report["repeat_candidates"], {"T1": 1})

    def test_bad_history_does_not_change_selection(self):
        plan = self.setup_run()
        folder = self.run_dir.parent / "broken"
        folder.mkdir()
        (folder / "00-run.md").write_bytes((self.run_dir / "00-run.md").read_bytes())
        (folder / "usage.jsonl").write_text("broken")
        self.assertEqual(self.cmd("stats")["skipped"], 1)
        self.assertEqual(self.cmd("model-plan", "--reuse-inventory", "--history")["plan"], plan)

    def test_failure_returns_only_current_linked_fix(self):
        self.setup_run()
        with tempfile.TemporaryDirectory() as state, patch.dict(os.environ, XDG_STATE_HOME=state):
            (self.run_dir / "04-tasks.md").write_text("## Planned tests\n- T1 fixture\n")
            self.cmd("memory", "save", "fixture", "--stage", "test-lite", "--note", "The fixture needs the unit target",
                     "--source", "package.json", "--failure", "T1")
            card = self.run_dir / "00-run.md"
            card_ops.write_lines(card, card_ops.update_author_families(card_ops.read_lines(card), "gpt", "gpt"))
            revision = self.cmd("revision")["revision"]
            self.cmd("verify", "--result", "pass", "--revision", revision)
            (self.run_dir / "05-review-log.md").write_text(
                f"## Adversarial\n**Result:** clean\n**Reviewed revision:** {revision}\n"
                f"## Quality\n**Result:** clean\n**Reviewed revision:** {revision}\n")
            data = self.cmd("prepare", "--next", "test-lite")
            attempt = data["assignment"]["attempt"]
            self.cmd("bind-and-record", "--stage", "test-lite", "--attempt", attempt, "--worker", "reviewer",
                     "--runtime", "local", "--model", data["launch"]["model"], "--family", "gemini",
                     "--effort", data["launch"]["effort"])
            (self.run_dir / "06-test-log.md").write_text("**Result:** fail\n")
            result = self.cmd("settle-and-route", "--stage", "test-lite", "--dispatch-id", attempt,
                              "--dispatch-worker", "reviewer", "--failure-id", "T1",
                              "--failure-kind", "environment", "--failure-evidence", "fixture missing")
            self.assertEqual(result["memory"][0]["key"], "fixture")
            self.assertEqual(result["route"]["phase"], "paused-wait")
            from _usage import read_rows
            self.assertEqual(read_rows(self.run_dir)[attempt + "/test-lite"]["failure_id"], "T1")
