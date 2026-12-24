"""Unit tests for my-dev-flow-v4 scripts/card-ops.py."""

import argparse
import importlib.util
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch


def load_mod(name: str, filename: str):
    path = pathlib.Path(__file__).with_name(filename)
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


card_ops = load_mod("card_ops", "card-ops.py")
next_step = load_mod("next_step", "next-step.py")
FIXTURE_COMMIT = "a" * 40


class CardOpsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, argv: list[str]):
        parser = card_ops.build_parser()
        args = parser.parse_args(argv)
        if (getattr(args, "revision", None) or "").startswith(("tree:", "worktree:fixture-")):
            # These state-machine fixtures have no repository. Git validation is tested separately.
            binding = {"source_commit": FIXTURE_COMMIT, "source_tree": "b" * 40}
            with patch.object(card_ops, "require_current_revision"), patch.object(
                card_ops, "require_verified_delivery_tree", return_value=binding
            ):
                return args.func(args)
        return args.func(args)

    def write_results(self, results):
        for name, result in results.items():
            (self.run_dir / name).write_text(f"**Result:** {result}\n", encoding="utf-8")

    @staticmethod
    def model_inventory():
        return [
            {"runtime": "native", "model": "gpt-6.2-sol", "family": "OpenAI",
             "efforts": ["medium", "high"], "capabilities": ["design", "code", "design-review", "code-review", "merge"]},
            {"runtime": "native", "model": "gemini-pro", "family": "Gemini",
             "efforts": ["high", "xhigh"], "capabilities": ["design-review", "code-review"]},
        ]

    def preflight(self, run, *args, inventory=None):
        with patch.object(card_ops.sys, "stdin", io.StringIO(json.dumps(
            self.model_inventory() if inventory is None else inventory
        ))):
            return run("model-plan", "--inventory", "-", *args)["plan"]

    def report_model(self, run, stage, attempt, worker, *, reviewer=False, effort="high"):
        return run("worker-model", "--stage", stage, "--attempt", attempt, "--worker", worker,
                   "--runtime", "native", "--model", "gemini-pro" if reviewer else "gpt-6.2-sol",
                   "--family", "gemini" if reviewer else "gpt", "--effort", effort)

    def test_workflow_identity_blocks_foreign_cards_and_recognizes_legacy_v4(self):
        run = str(self.run_dir)
        seed = ["seed", run, "--slug", "workflow-identity", "--mode", "simple"]
        card = self.run_dir / "00-run.md"
        self.run_cmd(seed)
        current = card.read_text()
        self.assertIn("- **Workflow:** my-dev-flow-v4\n", current)
        legacy = current.replace("- **Workflow:** my-dev-flow-v4\n", "")
        card.write_text(legacy)
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "ideation")
        for foreign in (
            legacy.replace("- **Run endpoint:** local\n", ""),
            current.replace("- **Workflow:** my-dev-flow-v4", "- **Workflow:** other-workflow"),
        ):
            card.write_text(foreign)
            self.assertEqual(next_step.evaluate(self.run_dir)["next"], "Stop — wrong workflow")
            for args in ([*seed, "--force"], ["finish", run, "--stage", "step-0"],
                         ["prompt", run, "--next", "ideation"]):
                with self.assertRaisesRegex(SystemExit, "Expected a my-dev-flow-v4 run card"):
                    self.run_cmd(args)
            self.assertEqual(card.read_text(), foreign)

    def test_worker_family_preserves_all_authors_across_fallbacks(self):
        run = str(self.run_dir)
        self.run_cmd(["seed", run, "--slug", "families", "--mode", "simple"])
        def family(stage, name):
            return self.run_cmd(["worker-family", run, "--stage", stage, "--family", name])
        with self.assertRaisesRegex(SystemExit, "no recorded Code author"):
            family("test-lite", "GPT")
        family("design-phase", "GPT")
        family("build", "Gemini")
        family("fix-review", "Claude")
        family("fix-tests", "gemini")
        with self.assertRaisesRegex(SystemExit, "recorded Design authors"):
            family("db-design-review", "GPT")
        for stage in ("lens-db", "code-review-phase", "smoke", "test-lite"):
            for author in ("Gemini", "Claude"):
                with self.subTest(stage=stage, author=author), self.assertRaisesRegex(SystemExit, "recorded Code authors"):
                    family(stage, author)
        family("design-verify-phase", "Gemini")
        family("test-lite", "GPT")
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertEqual(card_ops.get_field(lines, "Author families"), "Design: GPT | Code: Gemini, Claude")

    def bound_design(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        workflow = self.run_dir / ".my-docs/workflow/v4/design"
        run = lambda command, *args: self.run_cmd([command, str(workflow), *args])
        run("seed", "--slug", "design", "--mode", "simple", "--has", "no,no,no,no",
            "--bind-worktree", "--ideation-confirmed", "Fix rounding locally")
        self.preflight(run, "--same-family-quote", "Allow local same family review",
                       inventory=self.model_inventory()[:1])
        return workflow, run

    def test_prepare_balanced_consent_and_usage(self):
        workflow, run = self.bound_design()
        gpt = self.model_inventory()[0]
        args = ["--policy", "balanced", "--same-family-quote", "Allow two different local models"]
        with self.assertRaisesRegex(SystemExit, "independent"):
            self.preflight(run, *args, inventory=[gpt])
        with self.assertRaisesRegex(SystemExit, "same-family-quote"):
            self.preflight(run, "--policy", "balanced", inventory=[gpt])
        plan = self.preflight(run, *args, inventory=[gpt, {**gpt, "model": "gpt-z"}])
        self.assertNotEqual(plan["design"]["model"], plan["design-review"]["model"])
        with self.assertRaisesRegex(SystemExit, "evidence-ref"):
            run("prepare", "--next", "design-phase", "--evidence-ref", "bad")
        launch = run("prepare", "--next", "design-phase")
        attempt = launch["assignment"]["attempt"]
        with self.assertRaisesRegex(SystemExit, "unavailable"):
            run("prepare", "--next", "design-phase")
        run("dispatch", "--bind", attempt, "--worker", "planner")
        self.report_model(run, "design-phase", attempt, "planner")
        usage = ["usage", "--stage", "design-phase", "--attempt", attempt, "--input", "100"]
        with self.assertRaisesRegex(SystemExit, "exceed"):
            run(*usage, "--cached", "120")
        for _ in range(2):
            self.assertEqual(run(*usage, "--cached", "40")["uncached"], 60)
        self.assertEqual(run("usage")["observations"], 1)
        self.assertIsNone(run("usage")["output"])
        self.assertNotIn("uncached", (workflow / "00-run.md").read_text())

    def test_prepare_skim_bundle(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        workflow = self.run_dir / ".my-docs/workflow/v4/skim"
        run = lambda command, *args: self.run_cmd([command, str(workflow), *args])
        run("seed", "--slug", "skim", "--mode", "full", "--has", "no,no,no,no",
            "--bind-worktree", "--ideation-confirmed", "Analyze this new feature")
        self.preflight(run)
        gate = workflow / "01a-gate-a.md"
        gate.write_text("**Result:** ok\n")
        handoff = run("prepare", "--next", "skim")
        self.assertEqual(handoff["bundle"], ["skim", "analyze"])
        self.assertEqual(len(handoff["open"]), 2)
        self.assertIn("02-analysis.md", handoff["assignment"]["writes"])
        attempt = handoff["assignment"]["attempt"]
        run("dispatch", "--bind", attempt, "--worker", "author")
        self.report_model(run, "skim", attempt, "author")
        finish = ["finish", "--stage", "skim", "--model-attempt", attempt,
                  "--model-worker", "author", "--route"]
        (workflow / "02-skim.md").write_text("**Result:** done\n")
        with self.assertRaisesRegex(SystemExit, "both skim"):
            run(*finish)
        (workflow / "02-analysis.md").write_text("**Result:** done\n")
        self.assertEqual(run(*finish)["route"]["next"], "grill")

    def test_cumulative_budget_and_automatic_references(self):
        run = lambda command, *args: self.run_cmd([command, str(self.run_dir), *args])
        run("seed", "--slug", "budget", "--mode", "simple")
        (self.run_dir / "04-tasks.md").write_text("## Planned tests\n- T1 test\n" + "x" * 4200)
        (self.run_dir / "06-test-log.md").write_text("x" * 4200)
        out = run("prompt", "--next", "smoke")
        self.assertEqual(set(out["large_evidence"]), {"04-tasks.md", "06-test-log.md"})
        self.assertEqual(out["references"]["T1"], "04-tasks.md#T1")
        self.assertEqual(out["initial_evidence_tokens"], 1000)

    def test_design_resume_replay_and_delivery_during_review(self):
        workflow, run = self.bound_design()
        attempt = run("dispatch", "--stage", "design-phase")["dispatch"]["id"]
        run("dispatch", "--bind", attempt, "--worker", "author")
        self.report_model(run, "design-phase", attempt, "author")
        with self.assertRaisesRegex(SystemExit, "immutable"):
            self.report_model(run, "design-phase", attempt, "author", effort="medium")
        (workflow / "03-design.md").write_text("**Result:** done\n**Confidence:** high\n")
        (workflow / "02b-grill.md").write_text("**Result:** frontier-empty\n")
        self.assertEqual(next_step.evaluate(workflow)["next"], "dispatch-reconcile")
        finish = ["finish", "--stage", "design-phase", "--model-attempt", attempt,
                  "--model-worker", "author", "--round-bump"]
        run(*finish)
        self.assertTrue(run(*finish)["replayed"])
        self.assertEqual(card_ops.get_field(card_ops.read_lines(workflow / "00-run.md"), "Round"), "1")
        review = run("review-start", "--stage", "design-verify-phase")["review_dispatch"]
        self.report_model(run, "design-verify-phase", review, "reviewer")
        run("request-delivery", "--delivery-actions", "pr", "--quote", "Open a pull request now")
        self.assertEqual(next_step.evaluate(workflow)["next"], "review-reconcile")
        run("dispatch", "--retry", review, "--evidence", "reviewer stopped")
        self.assertEqual(next_step.evaluate(workflow)["next"], "model-plan")
        self.preflight(run, "--strict")
        self.assertEqual(next_step.evaluate(workflow)["next"], "design-verify-phase")

    def test_out_of_order_batch_rejected(self):
        workflow, run = self.bound_design()
        with self.assertRaisesRegex(SystemExit, "authorized"):
            run("parallel", "--set", "api-contract-review,db-design-review",
                "--review-inputs", run("review-inputs")["review_inputs"])
        self.assertEqual(next_step.evaluate(workflow)["next"], "design-phase")

    def test_concurrent_design_dispatch_and_late_return(self):
        workflow, run = self.bound_design()
        cmd = [sys.executable, "-B", str(pathlib.Path(__file__).with_name("card-ops.py")),
               "dispatch", str(workflow), "--stage", "design-phase"]
        workers = [subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                   for _ in range(2)]
        results = [worker.communicate(timeout=30) for worker in workers]
        self.assertEqual(sorted(w.returncode for w in workers), [0, 1], results)
        old = run("dispatch")["dispatch"]["id"]
        run("dispatch", "--bind", old, "--worker", "old")
        self.report_model(run, "design-phase", old, "old")
        (workflow / "03-design.md").write_text("**Result:** done\n")
        run("dispatch", "--retry", old, "--evidence", "launcher reports stopped after partial write")
        self.assertEqual(next_step.evaluate(workflow)["next"], "design-phase")
        new = run("dispatch", "--stage", "design-phase")["dispatch"]["id"]
        self.assertNotEqual(old, new)
        with self.assertRaisesRegex(SystemExit, "reserved attempt"):
            run("finish", "--stage", "design-phase", "--model-attempt", old, "--model-worker", "old")
        self.assertEqual(run("workers")["metrics"]["released"], 1)
        handoff = run("prompt", "--next", "design-phase")
        self.assertEqual(handoff["assignment"]["attempt"], new)
        self.assertEqual(handoff["launch"]["effort"], "medium")

    def test_author_inputs_and_repeated_release_guard(self):
        workflow, run = self.bound_design()
        launch = run("dispatch", "--stage", "design-phase", "--worker", "planner")["dispatch"]["id"]
        self.report_model(run, "design-phase", launch, "planner")
        (workflow / "01-idea.md").write_text("The user clarified the expected rounding mode.\n")
        with self.assertRaisesRegex(SystemExit, "Design inputs changed"):
            run("finish", "--stage", "design-phase", "--model-attempt", launch, "--model-worker", "planner")
        run("dispatch", "--retry", launch, "--evidence", "planner exited on obsolete inputs")
        replacement = run("dispatch", "--stage", "design-phase")["dispatch"]["id"]
        run("dispatch", "--retry", replacement, "--evidence", "launcher unavailable before launch")
        run("dispatch", "--stage", "design-phase")
        with self.assertRaisesRegex(SystemExit, "retry-evidence"):
            run("prompt", "--next", "design-phase")
        out = run("prompt", "--next", "design-phase", "--retry-evidence", "launcher available again")
        self.assertIn("04-tasks.md", out["assignment"]["writes"])

    def test_bound_parallel_capacity_and_resume(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        workflow = self.run_dir / ".my-docs/workflow/v4/waves"
        run = lambda command, *args: self.run_cmd([command, str(workflow), *args])
        run("seed", "--slug", "waves", "--mode", "full", "--has", "no,yes,yes,no",
            "--bind-worktree", "--ideation-confirmed", "Plan an API and a migration")
        self.assertEqual(self.preflight(run)["code"]["effort"], "high")
        for name, result in [("01a-gate-a", "ok"), ("02-skim", "done"), ("02-analysis", "done"),
                             ("02b-grill", "frontier-empty")]:
            (workflow / f"{name}.md").write_text(f"**Result:** {result}\n")
        launch = run("dispatch", "--stage", "design", "--worker", "designer")["dispatch"]["id"]
        self.report_model(run, "design", launch, "designer")
        (workflow / "03-design.md").write_text("**Result:** done\n")
        run("finish", "--stage", "design", "--model-attempt", launch, "--model-worker", "designer")
        stages = next_step.evaluate(workflow)["parallel_stages"]
        inputs = run("review-inputs")["review_inputs"]
        batch = run("parallel", "--set", ",".join(stages), "--review-inputs", inputs, "--capacity", "1")
        self.assertEqual(batch["launchable"], [stages[0]])
        with self.assertRaisesRegex(SystemExit, "capacity"):
            run("prompt", "--next", stages[1])
        for stage in stages:
            self.assertEqual(run("workers")["launchable"], [stage])
            worker = "worker-" + stage
            self.assertEqual(run("prompt", "--next", stage)["assignment"]["attempt"], batch["parallel_attempt"])
            run("parallel", "--worker", f"{stage}={worker}")
            self.report_model(run, stage, batch["parallel_attempt"], worker, reviewer=True)
            (workflow / card_ops.ISOLATED_DESIGN_REVIEWS[stage]).write_text("**Result:** clean\n")
            run("finish", "--stage", stage, "--parallel-done", stage,
                "--parallel-worker", f"{stage}={worker}", "--review-inputs", inputs)
        self.assertEqual(run("workers")["active"], {})
        self.assertEqual(run("workers")["metrics"]["settled"], 3)
        self.assertEqual(next_step.evaluate(workflow)["next"], "design-review")

    def test_same_family_preflight_requires_consent_and_independent_delivery_evidence(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        workflow = self.run_dir / ".my-docs/workflow/v4/model-policy"
        run = lambda command, *args: self.run_cmd([command, str(workflow), *args])
        run("seed", "--slug", "model-policy", "--mode", "simple", "--has", "no,no,no,no", "--bind-worktree",
            "--ideation-confirmed", "Fix rounding locally")
        gpt = self.model_inventory()[0]
        single_family = [gpt, {**gpt, "model": "gpt-6.3-astra", "family": "GPT-6"}]
        with self.assertRaisesRegex(SystemExit, "No launchable independent design/design-review pair"):
            self.preflight(run, inventory=single_family)
        self.assertEqual(next_step.evaluate(workflow)["next"], "model-plan")
        plan = self.preflight(run, "--same-family-quote", "Use a fresh GPT reviewer for this local change",
                              inventory=single_family)
        self.assertTrue(plan["design-review"]["same_family"])
        self.assertTrue(plan["code-review"]["same_family"])
        launch = run("dispatch", "--stage", "design-phase", "--worker", "design-author")["dispatch"]["id"]
        self.report_model(run, "design-phase", launch, "design-author")
        (workflow / "03-design.md").write_text("**Result:** done\n**Confidence:** high\n")
        (workflow / "02b-grill.md").write_text("**Result:** frontier-empty\n")
        (workflow / "04-tasks.md").write_text("## Planned tests\nNone\n")
        run("finish", "--stage", "design-phase", "--model-attempt", launch, "--model-worker", "design-author")
        review = run("review-start", "--stage", "design-verify-phase")
        with self.assertRaisesRegex(SystemExit, "fresh worker separate from the author"):
            self.report_model(run, "design-verify-phase", review["review_dispatch"], "design-author")
        review = run("review-start", "--stage", "design-verify-phase", "--reconciled", "The invalid reviewer stopped")
        self.report_model(run, "design-verify-phase", review["review_dispatch"], "fresh-reviewer")
        verdict = workflow / "03a-design-review-log.md"
        verdict.write_text("**Result:** clean\n")
        run("finish", "--stage", "design-verify-phase", "--review-dispatch", review["review_dispatch"],
            "--review-inputs", review["review_inputs"], "--model-worker", "fresh-reviewer")
        run("request-delivery", "--delivery-actions", "pr", "--quote", "Open a pull request now")
        self.assertEqual(next_step.evaluate(workflow)["next"], "model-plan")
        with self.assertRaisesRegex(SystemExit, "eligible simple local run"):
            self.preflight(run, "--same-family-quote", "Use the same family for delivery", inventory=single_family)
        self.preflight(run, "--strict")
        self.assertEqual(card_ops.read_first_result(verdict), "pending")
        self.assertEqual(next_step.evaluate(workflow)["next"], "design-verify-phase")

    def test_planning_milestones_survive_resume_and_prevent_build_reservation(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        subprocess.run([
            "git", "-C", str(self.run_dir), "-c", "user.name=Tests", "-c", "user.email=tests@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "--allow-empty", "--quiet", "-m", "fixture baseline",
        ], check=True)
        workflow = self.run_dir / ".my-docs/workflow/v4/plan"
        run = lambda command, *args: self.run_cmd([command, str(workflow), *args])
        run("seed", "--slug", "plan", "--mode", "simple", "--has", "no,no,no,no", "--bind-worktree",
            "--stop-after", "plan", "--ideation-confirmed", "Plan the change and stop after the plan")
        self.assertEqual(next_step.evaluate(workflow)["next"], "model-plan")
        plan = self.preflight(run)
        self.assertEqual(set(plan), {"design", "design-review"})
        self.assertEqual(plan["design-review"]["effort"], "high")
        launch = run("dispatch", "--stage", "design-phase", "--worker", "planner")["dispatch"]["id"]
        self.report_model(run, "design-phase", launch, "planner")
        (workflow / "03-design.md").write_text("**Result:** done\n**Confidence:** high\n")
        (workflow / "02b-grill.md").write_text("**Result:** frontier-empty\n")
        self.assertEqual(next_step.evaluate(workflow)["next"], "dispatch-reconcile")
        (workflow / "04-tasks.md").write_text("## Planned tests\n- T1 checks the outcome\n")
        self.assertEqual(run("finish", "--stage", "design-phase", "--model-attempt", launch,
                             "--model-worker", "planner", "--route")["route"]["milestone"], "plan")
        self.assertEqual(next_step.evaluate(workflow)["phase"], "paused-wait")
        run("milestone", "--after", "design-review", "--quote", "Continue through design review")
        prepared = run("prepare", "--next", "design-verify-phase")
        review = prepared["snapshot"]
        self.assertEqual(prepared["assignment"]["attempt"], review["review_dispatch"])
        self.report_model(run, "design-verify-phase", review["review_dispatch"], "design-reviewer", reviewer=True, effort="xhigh")
        (workflow / "03a-design-review-log.md").write_text("**Result:** clean\n")
        (workflow / "04a-tdd-test-review.md").write_text("**Result:** clean\n")
        run("finish", "--stage", "design-verify-phase", "--review-dispatch", review["review_dispatch"],
            "--review-inputs", review["review_inputs"], "--model-worker", "design-reviewer")
        self.assertEqual(next_step.evaluate(workflow)["milestone"], "design-review")
        with self.assertRaisesRegex(SystemExit, "not ready"):
            run("scope", "--stage", "build", "--owned", "source", "--git-baseline")
        run("milestone", "--after", "gate-b", "--quote", "Settle Gate B and then stop")
        run("gate-b", "--tier", "auto")
        self.assertEqual(next_step.evaluate(workflow)["milestone"], "gate-b")
        original = (workflow / "04-tasks.md").read_text()
        (workflow / "04-tasks.md").write_text("changed during pause\n")
        self.assertEqual(next_step.evaluate(workflow)["milestone"], "gate-b")
        (workflow / "04-tasks.md").write_text(original)
        run("milestone", "--after", "none", "--quote", "Start Build now")
        self.assertEqual(next_step.evaluate(workflow)["next"], "model-plan")
        self.assertEqual(self.preflight(run)["code"]["effort"], "medium")
        self.assertEqual(next_step.evaluate(workflow)["next"], "build")
        attempt = run("prepare", "--next", "build", "--owned", "source,other",
                      "--specialist-slots", "2")["assignment"]["attempt"]
        run("writer", "--worker", f"{attempt}=builder")
        (self.run_dir / "source").write_text("verified source\n")
        verified = run("revision")["revision"]
        verify = ["verify", "--writer-attempt", attempt, "--scope-compare", "dispatch",
                  "--result", "pass", "--revision", verified]
        with self.assertRaisesRegex(SystemExit, "effective worker-model metadata"):
            run(*verify)
        self.report_model(run, "build", attempt, "builder")
        child = lambda *args: run("specialist", "--writer-attempt", attempt, *args)["child"]
        first = child("--reserve", "S1", "--owned", "source")["id"]
        with self.assertRaisesRegex(SystemExit, "disjoint"):
            child("--reserve", "S2", "--owned", "source")
        with self.assertRaisesRegex(SystemExit, "scope"):
            child("--reserve", "S2", "--owned", "../outside")
        second = child("--reserve", "S2", "--owned", "other")["id"]
        with self.assertRaisesRegex(SystemExit, "slots"):
            child("--reserve", "S3", "--owned", "other")
        child("--bind", first, "--worker", "child-1", "--model", "gpt-6.2-sol",
              "--family", "gpt", "--runtime", "native", "--effort", "high")
        self.assertEqual(len(run("workers")["active"]), 3)
        with self.assertRaisesRegex(SystemExit, "specialists"):
            run(*verify)
        with self.assertRaisesRegex(SystemExit, "specialists"):
            run("writer", "--retry", attempt, "--evidence", "lead stopped")
        child("--complete", first, "--worker", "child-1", "--evidence", "S1 red and green in Build log")
        child("--stopped", second, "--evidence", "S2 never launched, lead finished the slice")
        with self.assertRaisesRegex(SystemExit, "pending specialist"):
            child("--complete", second, "--worker", "late", "--evidence", "stale")
        self.assertEqual(len(run("workers")["active"]), 1)
        combined = ["settle-and-route", "--stage", "build", "--writer-attempt", attempt,
                    "--writer-worker", "builder", "--result", "pass", "--revision", verified]
        before = (workflow / "00-run.md").read_bytes()
        with self.assertRaisesRegex(SystemExit, "differs"):
            run(*combined[:-1], "worktree:stale")
        self.assertEqual((workflow / "00-run.md").read_bytes(), before)
        self.assertIn("route", run(*combined))
        self.assertEqual(run("writer")["attempt"], {})

    def test_same_test_failure_pauses_after_successful_verify_repairs(self):
        root = str(self.run_dir)
        stage = "test-lite"
        revision = "worktree:fixture-repair"
        self.run_cmd(["seed", root, "--slug", "repair", "--mode", "simple", "--has", "no,no,no,no"])
        verify = ["verify", root, "--result", "pass", "--revision", revision]
        self.run_cmd(verify)
        self.write_clean_review(self.run_dir)
        for cycle in range(3):
            self.write_results({"06-test-log.md": "fail"})
            route = self.run_cmd(["finish", root, "--stage", stage, "--route", "--failure-kind", "regression",
                                  "--failure-id", "T1", "--failure-evidence", "invoice total differs by one cent"])["route"]
            if cycle < 2:
                self.assertEqual(route["next"], "fix-tests")
                self.run_cmd(verify)
                self.assertEqual(self.run_cmd(["finish", root, "--stage", "fix-tests", "--route"])["route"]["next"], stage)
        self.assertEqual(route["phase"], "paused-wait")
        self.assertEqual(next_step.evaluate(self.run_dir)["blocked_by"], ["repair limit reached"])
        retry = ["retry-failure", root, "--stage", stage, "--id", "T1", "--evidence", "Inspected unchanged fixture"]
        with self.assertRaisesRegex(SystemExit, "--quote"):
            self.run_cmd(retry)
        self.run_cmd([*retry, "--quote", "Run another repair cycle"])
        self.write_results({"06-test-log.md": "fail"})
        route = self.run_cmd(["finish", root, "--stage", stage, "--route", "--failure-kind", "environment",
                              "--failure-id", "T1", "--failure-evidence", "Fixture service did not start"])["route"]
        self.assertEqual(route["phase"], "paused-wait")
        recovered = self.run_cmd(["retry-failure", root, "--stage", stage, "--id", "T1",
                                  "--evidence", "Fixture health check passed"])
        self.assertEqual(recovered["route"]["next"], stage)

    def test_bound_evidence_dispatch_recovers_and_rejects_late_and_changed_inputs(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        workflow = self.run_dir / ".my-docs/workflow/v4/evidence"
        run = lambda command, *args: self.run_cmd([command, str(workflow), *args])
        run("seed", "--slug", "evidence", "--mode", "simple", "--has", "no,no,no,no", "--bind-worktree")
        self.preflight(run)
        card = workflow / "00-run.md"
        lines = card_ops.update_author_families(card_ops.read_lines(card), "gpt", "gpt")
        card_ops.write_lines(card, lines)
        code = self.run_dir / "source"
        code.write_text("verified code")
        revision = run("revision")["revision"]
        run("verify", "--result", "pass", "--revision", revision)
        self.write_clean_review(workflow)
        route = next_step.evaluate(workflow)
        self.assertEqual(route["skill"], "my-dev-flow-v4-test")
        self.assertTrue(route["requires_dispatch"])
        with self.assertRaisesRegex(SystemExit, "Reserve"):
            run("prompt", "--next", "test-lite")
        run("prepare", "--next", "test-lite")
        first = run("dispatch")["dispatch"]
        handoff = run("prompt", "--next", "test-lite")["snapshot"]
        self.assertEqual(handoff["dispatch_id"], first["id"])
        self.assertNotIn("dispatch_worker", handoff)
        self.assertEqual(next_step.evaluate(workflow)["next"], "dispatch-reconcile")
        with self.assertRaisesRegex(SystemExit, "in-flight dispatch"):
            run("finish", "--stage", "test-lite", "--dispatch-id", first["id"])
        run("dispatch", "--bind", first["id"], "--worker", "worker-1")
        self.assertEqual(run("prompt", "--next", "test-lite")["snapshot"]["dispatch_worker"], "worker-1")
        with self.assertRaisesRegex(SystemExit, "different worker"):
            run("dispatch", "--bind", first["id"], "--worker", "another-worker")
        with self.assertRaisesRegex(SystemExit, "differs from the preflight selection"):
            self.report_model(run, "test-lite", first["id"], "worker-1")
        with self.assertRaisesRegex(SystemExit, "fresh worker attempt"):
            self.report_model(run, "test-lite", first["id"], "worker-1", reviewer=True)
        plan = workflow / "04-tasks.md"
        plan.write_text("changed test plan\n")
        with self.assertRaisesRegex(SystemExit, "inputs changed"):
            run("finish", "--stage", "test-lite", "--dispatch-id", first["id"], "--dispatch-worker", "worker-1")
        run("dispatch", "--retry", first["id"], "--evidence", "Worker 1 stopped")
        second = run("dispatch", "--stage", "test-lite", "--worker", "worker-2")["dispatch"]
        with self.assertRaisesRegex(SystemExit, "in-flight dispatch"):
            run("finish", "--stage", "test-lite", "--dispatch-id", first["id"], "--dispatch-worker", "worker-1")
        updated = card_ops.get_field(card_ops.read_lines(workflow / "00-run.md"), "Last verify-pass at")
        (workflow / "06-test-log.md").write_text(
            f"**Result:** success\n**Test path last run:** lite\n**Updated:** {updated}\n**Verified revision:** {revision}\n"
        )
        finish = ["finish", "--stage", "test-lite", "--dispatch-id", second["id"], "--dispatch-worker", "worker-2", "--route"]
        with self.assertRaisesRegex(SystemExit, "effective worker-model metadata"):
            run(*finish)
        self.report_model(run, "test-lite", second["id"], "worker-2", reviewer=True, effort="xhigh")
        self.assertEqual(run(*finish)["route"]["next"], "finish-local")
        self.assertTrue(run(*finish)["replayed"])
        with patch.object(card_ops, "binding_error", return_value="Use the original v4 skill root and revision to resume"):
            with self.assertRaisesRegex(SystemExit, "original v4 skill root"):
                run("finish-local")
        run("finish-local")

    def write_clean_review(self, run_dir):
        revision = card_ops.get_field(card_ops.read_lines(run_dir / "00-run.md"), "Last verify revision")
        (run_dir / "05-review-log.md").write_text(
            f"## Adversarial\n**Result:** clean\n**Reviewed revision:** {revision}\n"
            f"## Quality\n**Result:** clean\n**Reviewed revision:** {revision}\n",
            encoding="utf-8",
        )

    def stamp_design_fixture(self):
        """Set up already-reviewed inputs for tests that exercise a later gate."""
        card = self.run_dir / "00-run.md"
        lines = card_ops.read_lines(card)
        fields, _ = next_step.parse_card("\n".join(lines))
        inputs = card_ops.design_artifact_inputs(self.run_dir, fields)
        receipts = {path.name: card_ops.design_review_receipt(path, inputs)
                    for path in self.run_dir.glob("03a-*.md")}
        tdd = self.run_dir / "04a-tdd-test-review.md"
        if tdd.is_file():
            receipts[tdd.name] = card_ops.design_review_receipt(tdd, inputs)
        card_ops.write_lines(card, card_ops.set_field(lines, "Design review receipts", json.dumps(receipts)))

    def test_failed_atomic_replace_preserves_card(self):
        card = self.run_dir / "00-run.md"
        card.write_text("original\n", encoding="utf-8")
        with patch.object(card_ops.os, "replace", side_effect=OSError("interrupted write")):
            with self.assertRaisesRegex(OSError, "interrupted write"):
                card_ops.write_lines(card, ["replacement"])
        self.assertEqual(card.read_text(encoding="utf-8"), "original\n")
        self.assertEqual(list(self.run_dir.iterdir()), [card])

    def test_worktree_revision_ignores_run_artifacts_and_survives_staging(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True, capture_output=True)
        workflow = self.run_dir / ".my-docs" / "workflow" / "run"
        workflow.mkdir(parents=True)
        source = self.run_dir / "source.txt"
        source.write_text("verified contents\n", encoding="utf-8")
        revision = card_ops.worktree_revision(self.run_dir, workflow)
        (workflow / "06-test-log.md").write_text("test evidence\n", encoding="utf-8")
        graph = workflow / "context" / "graphify-out" / "graph.json"
        graph.parent.mkdir(parents=True)
        graph.write_text('{"nodes": [], "links": []}\n', encoding="utf-8")
        subprocess.run(["git", "-C", str(self.run_dir), "add", "source.txt"], check=True, capture_output=True)
        self.assertEqual(card_ops.worktree_revision(self.run_dir, workflow), revision)
        source.write_text("changed contents\n", encoding="utf-8")
        self.assertNotEqual(card_ops.worktree_revision(self.run_dir, workflow), revision)

    def test_local_endpoint_finishes_on_passing_current_evidence(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True, capture_output=True)
        workflow = self.run_dir / ".my-docs" / "workflow" / "local"
        source = self.run_dir / "source.txt"
        source.write_text("verified\n", encoding="utf-8")
        self.run_cmd(["seed", str(workflow), "--slug", "local", "--mode", "simple",
                      "--profile", "lite", "--has", "no,no,no,no"])
        with self.assertRaisesRegex(SystemExit, "not ready"):
            self.run_cmd(["finish-local", str(workflow)])
        revision = self.run_cmd(["revision", str(workflow)])["revision"]
        self.run_cmd(["verify", str(workflow), "--result", "pass", "--revision", revision])
        card = workflow / "00-run.md"
        updated = card_ops.get_field(card_ops.read_lines(card), "Last verify-pass at")
        self.write_clean_review(workflow)
        (workflow / "06-test-log.md").write_text(
            f"**Result:** success\n**Test path last run:** lite\n**Updated:** {updated}\n**Verified revision:** {revision}\n"
        )
        self.assertEqual(next_step.evaluate(workflow)["next"], "finish-local")
        source.write_text("new edit\n", encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "Working tree differs"):
            self.run_cmd(["finish-local", str(workflow)])
        source.write_text("verified\n", encoding="utf-8")
        self.run_cmd(["finish-local", str(workflow)])
        self.assertEqual(next_step.evaluate(workflow)["next"], "Stop")
        self.assertEqual(card_ops.get_field(card_ops.read_lines(card), "Gate C execution"), "none")
        self.run_cmd(["request-delivery", str(workflow), "--quote", "Please open a draft pull request.",
                      "--delivery-actions", "pr", "--delivery-target", 'pr={"draft":true}'])
        self.assertEqual(next_step.evaluate(workflow)["next"], "gate-c")
        self.assertEqual(card_ops.get_field(card_ops.read_lines(card), "Gate C approved"), "none")

    def seed_api_db_reviews(self, workflow):
        self.run_cmd(["seed", str(workflow), "--slug", workflow.name, "--mode", "full",
                      "--has", "no,yes,yes,no", "--ideation-confirmed", "Plan endpoint and migration"])
        for name, result in [("01a-gate-a", "ok"), ("02-skim", "done"), ("02-analysis", "done"),
                             ("02b-grill", "frontier-empty"), ("03-design", "done")]:
            (workflow / f"{name}.md").write_text(f"**Result:** {result}\n")

    def test_parallel_resume_retries_only_interrupted_stage(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        workflow = self.run_dir / ".my-docs/workflow/parallel"
        self.seed_api_db_reviews(workflow)
        stages = "api-contract-review,db-design-review"
        inputs = self.run_cmd(["review-inputs", str(workflow)])["review_inputs"]
        self.run_cmd(["parallel", str(workflow), "--set", stages, "--review-inputs", inputs])
        self.run_cmd(["parallel", str(workflow), "--worker", "api-contract-review=worker-1"])
        self.run_cmd(["parallel", str(workflow), "--worker", "db-design-review=worker-2"])
        for name in ("03a-api-contract-review.md", "03a-db-design-review.md"):
            (workflow / name).write_text("**Result:** clean\n")
        self.run_cmd(["finish", str(workflow), "--stage", "api-contract-review",
                      "--parallel-done", "api-contract-review", "--review-inputs", inputs,
                      "--parallel-worker", "api-contract-review=worker-1"])
        pending = self.run_cmd(["parallel", str(workflow)])
        self.assertEqual(pending["workers"], {"db-design-review": "worker-2"})
        self.assertEqual(pending["review_inputs"], inputs)
        with self.assertRaisesRegex(SystemExit, "worker stopped"):
            self.run_cmd(["parallel", str(workflow), "--retry", "db-design-review"])
        self.run_cmd(["parallel", str(workflow), "--retry", "db-design-review",
                      "--evidence", "Worker stopped during dispatch without a completed receipt"])
        self.assertEqual(self.run_cmd(["parallel", str(workflow)])["pending_parallel"], [])
        self.assertEqual(card_ops.read_first_result(workflow / "03a-api-contract-review.md"), "clean")
        self.assertEqual(card_ops.read_first_result(workflow / "03a-db-design-review.md"), "pending")

    def test_changed_fix_tests_revision_requires_new_review_before_completion(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        workflow = self.run_dir / ".my-docs/workflow/fix"
        run = str(workflow)
        self.run_cmd(["seed", run, "--slug", "fix", "--mode", "simple", "--has", "no,no,no,no"])
        source = self.run_dir / "source.txt"
        source.write_text("initial\n")
        initial = self.run_cmd(["revision", run])["revision"]
        self.run_cmd(["verify", run, "--result", "pass", "--revision", initial])
        self.write_clean_review(workflow)
        test_log = workflow / "06-test-log.md"
        test_log.write_text("**Result:** fail\n**Test path last run:** lite\n")
        source.write_text("repaired\n")
        repaired = self.run_cmd(["revision", run])["revision"]
        self.run_cmd(["verify", run, "--result", "pass", "--revision", repaired])
        self.run_cmd(["finish", run, "--stage", "fix-tests"])
        self.assertEqual(next_step.first_result(test_log), "pending")
        self.assertEqual(next_step.evaluate(workflow)["next"], "code-review-phase")

        updated = card_ops.get_field(card_ops.read_lines(workflow / "00-run.md"), "Last verify-pass at")
        test_log.write_text(
            f"**Result:** success\n**Test path last run:** lite\n**Updated:** {updated}\n**Verified revision:** {repaired}\n"
        )
        with self.assertRaisesRegex(SystemExit, "Local completion is not ready"):
            self.run_cmd(["finish-local", run])
        self.write_clean_review(workflow)
        self.assertEqual(next_step.evaluate(workflow)["next"], "finish-local")

    def test_parallel_lens_finish_requires_its_own_worker_and_revision(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        workflow = self.run_dir / ".my-docs/workflow/lenses"
        run = str(workflow)
        self.run_cmd(["seed", run, "--slug", "lenses", "--mode", "full", "--profile", "lite", "--has", "no,yes,yes,no"])
        revision = self.run_cmd(["revision", run])["revision"]
        self.run_cmd(["verify", run, "--result", "pass", "--revision", revision])
        self.write_clean_review(workflow)
        self.run_cmd(["lens-plan", run, "--auto"])
        batch = self.run_cmd(["parallel", run, "--set", "lens-api,lens-db", "--capacity", "1"])
        self.assertEqual(batch["launchable"], ["lens-api"])
        self.run_cmd(["parallel", run, "--worker", "lens-api=worker-api"])
        with self.assertRaisesRegex(SystemExit, "distinct worker ID"):
            self.run_cmd(["parallel", run, "--worker", "lens-db=worker-api"])
        with self.assertRaisesRegex(SystemExit, "capacity"):
            self.run_cmd(["parallel", run, "--worker", "lens-db=worker-db"])
        command = ["finish", run, "--stage", "lens-api", "--parallel-done"]
        with self.assertRaisesRegex(SystemExit, "completed pending stage"):
            self.run_cmd([*command, "lens-api,lens-db"])
        with self.assertRaisesRegex(SystemExit, "matching --parallel-worker"):
            self.run_cmd([*command, "lens-api", "--parallel-worker", "lens-api=worker-db"])
        receipt = [*command, "lens-api", "--parallel-worker", "lens-api=worker-api"]
        lens = workflow / "05-lens-api.md"
        lens.write_text("**Result:** clean\n**Reviewed revision:** worktree:previous\n")
        with self.assertRaisesRegex(SystemExit, "dispatch revision"):
            self.run_cmd(receipt)
        lens.write_text(f"**Result:** pending\n**Reviewed revision:** {revision}\n")
        with self.assertRaisesRegex(SystemExit, "verdict"):
            self.run_cmd(receipt)
        lens.write_text(f"**Result:** clean\n**Reviewed revision:** {revision}\n")
        self.run_cmd(receipt)
        self.assertEqual(self.run_cmd(["workers", run])["launchable"], ["lens-db"])
        with self.assertRaisesRegex(SystemExit, "distinct worker ID"):
            self.run_cmd(["parallel", run, "--worker", "lens-db=worker-api"])
        self.run_cmd(["parallel", run, "--worker", "lens-db=worker-db"])
        self.assertEqual(self.run_cmd(["parallel", run])["workers"], {"lens-db": "worker-db"})

    def test_delivery_carries_the_verified_commit_into_following_actions(self):
        def git(*commands):
            return subprocess.run(
                ["git", "-C", str(self.run_dir), "-c", "user.name=Fixture",
                 "-c", "user.email=fixture@example.test", *commands],
                check=True, text=True, capture_output=True,
            ).stdout.strip()

        git("init", "-q")
        for name in ("source.txt", "fixture.txt"):
            (self.run_dir / name).write_text("original\n", encoding="utf-8")
        git("add", "source.txt", "fixture.txt")
        git("commit", "-qm", "Base revision")
        base = git("rev-parse", "HEAD")
        git("checkout", "-qb", "feature")
        workflow = self.run_dir / ".my-docs" / "workflow" / "deliver"
        self.run_cmd(["seed", str(workflow), "--slug", "deliver", "--mode", "simple",
                      "--profile", "lite", "--has", "no,no,no,no", "--endpoint", "delivery"])
        (self.run_dir / "unrelated.txt").write_text("pre-existing edit\n")
        self.run_cmd(["scope", str(workflow), "--owned", "source.txt,fixture.txt", "--git-baseline"])
        for name in ("source.txt", "fixture.txt"):
            (self.run_dir / name).write_text("verified change\n", encoding="utf-8")
        revision = self.run_cmd(["revision", str(workflow)])["revision"]
        self.run_cmd(["verify", str(workflow), "--result", "pass", "--revision", revision])
        updated = card_ops.get_field(card_ops.read_lines(workflow / "00-run.md"), "Last verify-pass at")
        self.write_clean_review(workflow)
        (workflow / "06-test-log.md").write_text(
            f"**Result:** success\n**Test path last run:** lite\n**Updated:** {updated}\n**Verified revision:** {revision}\n"
        )
        commit = json.dumps({"repo": "example/project", "branch": "feature", "default_branch": "main"})
        push = json.dumps({"repo": "example/project", "remote": "origin",
                           "ref": "refs/heads/feature", "default_ref": "refs/heads/main"})
        self.run_cmd(["gate-c", str(workflow), "--actions", "commit,push", "--target", f"commit={commit}",
                      "--target", f"push={push}", "--revision", revision, "--quote", "Commit and push feature."])
        commit_start = ["gate-c-start", str(workflow), "--action", "commit",
                        "--target", commit, "--revision", revision]
        git("add", "source.txt", "fixture.txt", "unrelated.txt")
        with self.assertRaisesRegex(SystemExit, "outside delivery scope or dirty before Build: unrelated.txt"):
            self.run_cmd(commit_start)
        self.assertEqual((self.run_dir / "unrelated.txt").read_text(), "pre-existing edit\n")
        git("restore", "--staged", "--", "fixture.txt", "unrelated.txt")
        (self.run_dir / "unrelated.txt").unlink()
        revision = self.run_cmd(["revision", str(workflow)])["revision"]
        self.run_cmd(["verify", str(workflow), "--result", "pass", "--revision", revision])
        self.write_clean_review(workflow)
        updated = card_ops.get_field(card_ops.read_lines(workflow / "00-run.md"), "Last verify-pass at")
        (workflow / "06-test-log.md").write_text(
            f"**Result:** success\n**Test path last run:** lite\n**Updated:** {updated}\n**Verified revision:** {revision}\n"
        )
        self.run_cmd(["gate-c", str(workflow), "--actions", "commit,push", "--target", f"commit={commit}",
                      "--target", f"push={push}", "--revision", revision, "--quote", "Commit and push feature."])
        commit_start[-1] = revision
        with self.assertRaisesRegex(SystemExit, "fixture.txt"):
            self.run_cmd(commit_start)
        git("add", "fixture.txt")
        dispatch = self.run_cmd(commit_start)
        self.assertEqual(dispatch["commit_parent"], base)
        self.assertEqual(dispatch["staged_tree"], git("write-tree"))
        attempt = dispatch["attempt"]
        wrong_parent = git("commit-tree", dispatch["staged_tree"], "-m", "Unrelated history")
        with self.assertRaisesRegex(SystemExit, "approved staged tree or parent"):
            self.run_cmd(["gate-c-result", str(workflow), "--action", "commit", "--attempt", attempt,
                          "--result", "success", "--evidence", wrong_parent, "--source-commit", wrong_parent])
        git("commit", "-qm", "Verified delivery")
        delivered = git("rev-parse", "HEAD")
        self.run_cmd(["gate-c-result", str(workflow), "--action", "commit", "--attempt", attempt,
                      "--result", "success", "--evidence", delivered, "--source-commit", delivered])
        push_start = ["gate-c-start", str(workflow), "--action", "push",
                      "--target", push, "--revision", revision]
        with self.assertRaisesRegex(SystemExit, "recorded delivery receipt"):
            self.run_cmd([*push_start, "--source-commit", base])
        dispatch = self.run_cmd([*push_start, "--source-commit", delivered])
        self.assertEqual(dispatch["source_commit"], delivered)
        self.assertEqual(dispatch["source_tree"], git("rev-parse", "HEAD^{tree}"))

    def test_gate_c_executes_partial_approval_and_reconciles_before_retry(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "delivery", "--mode", "simple", "--profile", "lite",
            "--has", "no,no,no,no", "--endpoint", "delivery",
        ])
        revision = "worktree:fixture-delivery"
        self.run_cmd(["verify", str(self.run_dir), "--result", "pass", "--revision", revision])
        card = self.run_dir / "00-run.md"
        verified_at = card_ops.get_field(card_ops.read_lines(card), "Last verify-pass at")
        self.write_clean_review(self.run_dir)
        test_log = self.run_dir / "06-test-log.md"
        test_log.write_text(
            f"**Result:** success\n**Test path last run:** lite\n**Updated:** {verified_at}\n**Verified revision:** {revision}\n",
            encoding="utf-8",
        )
        target = "origin feature → main"
        approve = ["gate-c", str(self.run_dir), "--revision", revision]
        self.run_cmd([*approve, "--actions", "pr", "--target", f"pr={target}", "--quote", "Yes, open the PR."])
        self.assertEqual(next_step.evaluate(self.run_dir)["gate_c_action"], "pr")
        start = ["gate-c-start", str(self.run_dir), "--action", "pr", "--source-commit", FIXTURE_COMMIT,
                 "--target", target, "--revision"]
        with self.assertRaisesRegex(SystemExit, "changed"):
            self.run_cmd([*start, "tree:different"])
        with self.assertRaisesRegex(SystemExit, "changed"):
            self.run_cmd([*start[:-3], "--target", "origin feature → release", "--revision", revision])
        attempt = self.run_cmd([*start, revision])["attempt"]
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-c-reconcile")
        with self.assertRaises(SystemExit):
            self.run_cmd([*start, revision])
        result = ["gate-c-result", str(self.run_dir), "--action", "pr", "--attempt"]
        with self.assertRaisesRegex(SystemExit, "attempt ID"):
            self.run_cmd([*result, "old-attempt", "--result", "success", "--evidence", "PR #42 found"])
        self.run_cmd([*result, attempt, "--result", "success", "--source-commit", FIXTURE_COMMIT,
                      "--evidence", "PR #42 found on approved head and base"])
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "Stop — stay paused")

        self.run_cmd([*approve, "--actions", "merge", "--target", "merge=origin PR #42",
                      "--quote", "Yes, merge PR #42."])
        self.assertEqual(next_step.evaluate(self.run_dir)["gate_c_action"], "merge")
        merge = self.run_cmd(["gate-c-start", str(self.run_dir), "--action", "merge", "--target", "origin PR #42",
                              "--revision", revision, "--source-commit", FIXTURE_COMMIT])
        self.run_cmd(["gate-c-result", str(self.run_dir), "--action", "merge", "--attempt", merge["attempt"],
                      "--result", "success", "--source-commit", FIXTURE_COMMIT,
                      "--evidence", "PR #42 merged at def456"])
        self.assertEqual(card_ops.get_field(card_ops.read_lines(card), "Status"), "done")

    def test_evidence_based_lenses_require_review_and_rederive(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-operational",
            "--mode", "simple", "--profile", "skip-review", "--has", "no,no,no,no",
            "--ideation-confirmed", "Update the CI publishing permissions and build cache",
        ])
        for token, evidence in (
            ("operational-security", "CI workflow changes the publishing permissions"),
            ("performance-check", "Build cache changes an explicitly measured CI latency target"),
        ):
            self.run_cmd(["note", str(self.run_dir), "--token", token, "--evidence", evidence])
        card = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertEqual(card_ops.get_field(card, "Review profile"), "lite")
        self.assertEqual(card_ops.get_field(card, "Has UI / API / DB / auth/PII/schema"), "no | no | no | no")
        self.run_cmd(["finish", str(self.run_dir), "--stage", "build"])
        self.run_cmd(["verify", str(self.run_dir), "--result", "pass", "--revision", "tree:abc123"])
        result = next_step.evaluate(self.run_dir)
        self.assertEqual(result["next"], "finalize-lens-plan")
        self.assertIn("security", result["reason"])
        self.assertIn("perf", result["reason"])

        result = self.run_cmd(["lens-plan", str(self.run_dir), "--auto"])
        self.assertEqual(result["lens_plan"], "security, perf")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "code-review-phase")
        self.write_clean_review(self.run_dir)
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "lens-security|lens-perf")

    def test_build_handoff_points_to_current_run_artifacts(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-evidence",
            "--mode", "simple", "--profile", "lite", "--has", "no,no,no,no",
        ])
        for name in ("02b-grill.md", "04-tasks.md", "06-test-log.md"):
            (self.run_dir / name).write_text("# Evidence\n", encoding="utf-8")
        handoff = self.run_cmd(["prompt", str(self.run_dir), "--next", "build"])
        self.assertEqual(handoff["evidence"], ["02b-grill.md", "04-tasks.md", "06-test-log.md"])
        prompt = card_ops.format_compact(handoff)
        self.assertIn("slug=20261219-evidence", prompt)
        self.assertIn("gen=0", prompt)
        self.assertIn("Evidence (relative to Run): 02b-grill.md, 04-tasks.md, 06-test-log.md", prompt)

    def test_short_ideation_confirmation_references_latest_playback(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-ideation",
            "--mode", "simple", "--profile", "lite", "--has", "no,no,no,no",
        ])
        idea_path = self.run_dir / "01-idea.md"
        note = ["note", str(self.run_dir), "--token", "ideation-confirmed", "--quote", "yes"]
        with self.assertRaisesRegex(SystemExit, "Missing 01-idea.md"):
            self.run_cmd([*note, "--idea-playback", "1"])

        idea_path.write_text(
            "# Idea\n\n### Playback 1\n\n> Export all rows.\n\n"
            "### Playback 2\n\n> Export visible rows.\n> Is that the intended scope?\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(SystemExit, "latest playback"):
            self.run_cmd([*note, "--idea-playback", "1"])
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "ideation")

        self.run_cmd([*note, "--idea-playback", "2"])
        self.run_cmd([*note, "--idea-playback", "2"])
        self.assertEqual(idea_path.read_text(encoding="utf-8").count('**User reply (verbatim):** "yes"'), 1)
        result = next_step.evaluate(self.run_dir)
        self.assertEqual(result["next"], "design-phase")
        self.assertEqual(result["validation_errors"], [])
        card = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertIn("01-idea.md#playback-2", card_ops.get_field(card, "Provenance"))

        with self.assertRaisesRegex(SystemExit, "different reply"):
            self.run_cmd([*note[:-1], "sure", "--idea-playback", "2"])
        with self.assertRaisesRegex(SystemExit, "requires --token ideation-confirmed"):
            self.run_cmd([
                "note", str(self.run_dir), "--token", "grill-skip", "--quote", "yes",
                "--idea-playback", "2",
            ])
        with self.assertRaisesRegex(SystemExit, "ready design"):
            self.run_cmd(["gate-b", str(self.run_dir), "--tier", "blocking", "--quote", "yes"])
        with self.assertRaisesRegex(SystemExit, "one --target"):
            self.run_cmd(["gate-c", str(self.run_dir), "--actions", "push", "--quote", "yes", "--revision", "tree:abc123"])

    def test_seed_gate_b_verify_and_validate_clean(self):
        self.run_cmd([
            "seed",
            str(self.run_dir),
            "--slug",
            "20261215-demo",
            "--mode",
            "simple",
            "--profile",
            "lite",
            "--has",
            "no,no,no,no",
            "--ideation-confirmed",
            "Fix rounding bug in tax helper",
        ])
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "design-phase")
        self.assertEqual(res["validation_errors"], [])

        # Complete design + design review, then auto-settle Gate B
        (self.run_dir / "03-design.md").write_text("# Design\n\n**Result:** done\n**Confidence:** high\n", encoding="utf-8")
        (self.run_dir / "03a-design-review-log.md").write_text("# DR\n\n**Result:** clean\n", encoding="utf-8")
        (self.run_dir / "04-tasks.md").write_text("# Tasks\n\n## Planned tests\n\nN/A\n", encoding="utf-8")
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        lines = card_ops.add_note_token(lines, "grill-skip")
        lines = card_ops.add_provenance(lines, "grill-skip", 'user: "Skip grill for small bugfix"')
        card_ops.write_lines(self.run_dir / "00-run.md", lines)

        self.stamp_design_fixture()
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-b")
        self.run_cmd(["gate-b", str(self.run_dir), "--tier", "auto"])
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "build")

        # Verify fail increments attempts, verify pass stamps ISO timestamp and settle-gen
        self.run_cmd(["verify", str(self.run_dir), "--result", "fail"])
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertEqual(card_ops.get_field(lines, "Verify attempts"), "1")

        self.run_cmd(["verify", str(self.run_dir), "--result", "pass", "--revision", "tree:abc123"])
        res_post = next_step.evaluate(self.run_dir)
        self.assertEqual(res_post["phase"], "post-build")
        self.assertEqual(res_post["next"], "code-review-phase")
        self.assertEqual(res_post["validation_errors"], [])

    def test_local_completion_recovers_writer_and_checks_acceptance_receipts(self):
        root = self.run_dir
        subprocess.run(["git", "init", "--quiet", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.com",
                        "commit", "--quiet", "--allow-empty", "-m", "fixture"], check=True)
        workflow = root / ".my-docs/workflow/rounding"
        run = lambda command, *args: self.run_cmd([command, str(workflow), *args])
        run("seed", "--slug", "rounding", "--mode", "simple", "--has", "no,no,no,no",
            "--ideation-confirmed", "Round the displayed total to two decimals")
        (workflow / "02b-grill.md").write_text("**Result:** frontier-empty\n")
        (workflow / "03-design.md").write_text("**Result:** done\n**Confidence:** high\n")
        (workflow / "04-tasks.md").write_text(
            "## Planned tests\n| Case | Name |\n| --- | --- |\n| T1 | rounds 1299 cents |\n"
            "## Vertical slices\n| Slice | Goal |\n| --- | --- |\n| S1 | display total |\n"
            "## Cross-slice checks\n| Check ID | Procedure |\n| --- | --- |\n| X1 | display and export agree |\n"
            "## Release and operational checks\n| Check ID | Control | Timing |\n| --- | --- | --- |\n"
            "| RC1 | fixture | pre-delivery |\n| RC2 | monitor | post-rollout |\n"
        )
        overview = workflow / "03a-design-review-log.md"
        overview.write_text("**Result:** clean\n")
        self.assertEqual(next_step.evaluate(workflow)["next"], "design-verify-phase")
        review = run("review-start", "--stage", "design-verify-phase")
        overview.write_text("**Result:** clean\n")
        (workflow / "04a-tdd-test-review.md").write_text("**Result:** clean\n")
        run("finish", "--stage", "design-verify-phase", "--review-inputs", review["review_inputs"],
            "--review-dispatch", review["review_dispatch"])
        run("gate-b", "--tier", "auto")
        scope = ["--stage", "build", "--owned", "invoice.py", "--git-baseline"]
        first_attempt = run("scope", *scope)["writer_attempt"]
        run("writer", "--worker", f"{first_attempt}=stopped-worker")
        writer = root / "invoice.py"
        writer.write_text("partial implementation\n")
        self.assertEqual(next_step.evaluate(workflow)["next"], "writer-reconcile")
        with self.assertRaisesRegex(SystemExit, "Reconcile the current writer"):
            run("scope", *scope)
        run("writer", "--retry", first_attempt, "--evidence", "Runtime confirms the worker stopped")
        self.assertEqual(writer.read_text(), "partial implementation\n")
        attempt = run("scope", *scope)["writer_attempt"]
        self.assertNotEqual(attempt, first_attempt)
        self.assertEqual(next_step.evaluate(workflow, active_writer=first_attempt)["skill"], "none")
        run("writer", "--worker", f"{attempt}=current-worker")
        self.assertEqual(next_step.evaluate(workflow, active_writer=attempt)["next"], "build")
        writer.write_text("verified implementation\n")
        revision = run("revision")["revision"]
        verify = ["--writer-attempt", attempt, "--result", "pass", "--scope-compare", "dispatch", "--revision", revision]
        run("verify", *verify)
        run("verify", *verify)
        self.assertEqual(run("writer")["attempt"]["verify"], "pass")
        with self.assertRaisesRegex(SystemExit, "in-flight writer"):
            run("finish", "--stage", "build", "--writer-attempt", attempt, "--writer-worker", "wrong-worker")
        run("finish", "--stage", "build", "--writer-attempt", attempt, "--writer-worker", "current-worker")
        self.write_clean_review(workflow)
        updated = card_ops.get_field(card_ops.read_lines(workflow / "00-run.md"), "Last verify-pass at")
        log = workflow / "06-test-log.md"
        summary = f"**Result:** success\n**Test path last run:** lite\n**Updated:** {updated}\n**Verified revision:** {revision}\n"
        table = ("## Acceptance evidence\n| Case | Required | Procedure | Red | Outcome | Inputs | Environment | Revision | Ref | Plan |\n"
                 "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n")
        inputs = run("check-inputs", "--environment", "fixture")["checks"]
        def row(case, outcome, tested, environment="fixture", evidence="suite run 1"):
            return f"| {case} | yes | pytest | seen | {outcome} | invoice | {environment} | {tested} | {evidence} | {inputs[case]} |\n"

        log.write_text(summary + table + row("T1", "PASS: receipt", revision) + row("S1", "PASS: old run", "worktree:old"))
        self.assertEqual(next_step.evaluate(workflow)["blocked_by"], ["RC1", "S1", "X1"])
        with self.assertRaisesRegex(SystemExit, "Acceptance evidence unpaid"):
            run("finish-local")
        passing = log.read_text() + "".join(row(case, "PASS: current run", revision) for case in ("S1", "X1", "RC1"))
        log.write_text(passing + row("T1", "BLOCKED: fixture missing", revision))
        self.assertEqual(next_step.evaluate(workflow)["blocked_by"], ["T1"])
        log.write_text(passing + row("T1", "PASS: ok", revision, environment="", evidence=""))
        self.assertEqual(next_step.evaluate(workflow)["blocked_by"], ["T1"])
        log.write_text(passing + row("T1", "PASS: observed old environment", revision, environment="different fixture"))
        self.assertEqual(next_step.evaluate(workflow)["blocked_by"], ["T1"])
        log.write_text(passing)
        run("finish-local")
        self.assertEqual(next_step.evaluate(workflow)["next"], "Stop")

    def test_design_review_dispatch_rejects_changed_worktree_and_later_plan_edits(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        workflow = self.run_dir / ".my-docs/workflow/design"
        run = lambda command, *args: self.run_cmd([command, str(workflow), *args])
        run("seed", "--slug", "design", "--mode", "simple", "--has", "no,no,no,no",
            "--ideation-confirmed", "Fix rounding for invoices")
        (workflow / "02b-grill.md").write_text("**Result:** frontier-empty\n")
        (workflow / "03-design.md").write_text("**Result:** done\n**Confidence:** high\n")
        verdict = workflow / "03a-design-review-log.md"
        dispatch = run("review-start", "--stage", "design-verify-phase")
        (self.run_dir / "source.py").write_text("changed source input\n")
        verdict.write_text("**Result:** clean\n")
        result = run("finish", "--stage", "design-verify-phase", "--review-dispatch", dispatch["review_dispatch"],
                     "--review-inputs", dispatch["review_inputs"], "--route")
        self.assertIn(verdict.name, result["stale_review"])
        self.assertEqual(result["route"]["next"], "design-verify-phase")
        dispatch = run("review-start", "--stage", "design-verify-phase")
        verdict.write_text("**Result:** clean\n")
        run("finish", "--stage", "design-verify-phase", "--review-dispatch", dispatch["review_dispatch"],
            "--review-inputs", dispatch["review_inputs"])
        self.assertEqual(next_step.evaluate(workflow)["next"], "gate-b")
        (self.run_dir / "source.py").write_text("changed source after a clean review\n")
        expired = run("gate-b", "--tier", "auto")
        self.assertEqual(expired["action"], "gate-b-review-stale")
        self.assertEqual(expired["route"]["next"], "design-verify-phase")
        dispatch = run("review-start", "--stage", "design-verify-phase")
        verdict.write_text("**Result:** clean\n")
        run("finish", "--stage", "design-verify-phase", "--review-dispatch", dispatch["review_dispatch"],
            "--review-inputs", dispatch["review_inputs"])
        (workflow / "04-tasks.md").write_text("## Planned tests\n- T1 verifies rounding\n")
        with self.assertRaisesRegex(SystemExit, "review is not clean"):
            run("gate-b", "--tier", "auto")
        self.assertEqual(next_step.evaluate(workflow)["next"], "design-verify-phase")

    def test_has_flip_bumps_gen_drops_skip_review_and_resets_03a(self):
        self.run_cmd([
            "seed",
            str(self.run_dir),
            "--slug",
            "20261215-skip",
            "--mode",
            "simple",
            "--profile",
            "skip-review",
            "--has",
            "no,no,no,no",
            "--ideation-confirmed",
            "Update copy in footer",
        ])
        self.write_results({"02b-grill.md": "frontier-empty", "03-design.md": "done", "03a-design-review-log.md": "clean"})
        (self.run_dir / "03-design.md").write_text("**Result:** done\n**Confidence:** high\n")
        self.stamp_design_fixture()
        self.run_cmd(["gate-b", str(self.run_dir), "--tier", "auto"])

        out = self.run_cmd(["has-flip", str(self.run_dir), "--api", "yes"])
        self.assertEqual(out["flipped_yes"], ["api"])

        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertEqual(card_ops.get_field(lines, "Review profile"), "lite")
        self.assertEqual(card_ops.get_field(lines, "Gate B settle gen"), "1")
        self.assertNotIn("gate-b auto", (card_ops.get_field(lines, "Notes") or "").lower())
        self.assertEqual(next_step.first_result(self.run_dir / "03a-design-review-log.md"), "pending")

    def test_stale_backloop_upgrade_and_parallel(self):
        self.run_cmd([
            "seed",
            str(self.run_dir),
            "--slug",
            "20261215-full",
            "--mode",
            "simple",
            "--profile",
            "lite",
            "--has",
            "no,no,no,no",
            "--ideation-confirmed",
            "Add helper",
        ])
        (self.run_dir / "05-review-log.md").write_text(
            "# Review\n\n**Overall Result:** clean\n\n## Adversarial\n**Result:** clean\n\n## Quality\n**Result:** clean\n",
            encoding="utf-8",
        )
        (self.run_dir / "06-test-log.md").write_text(
            "# Test\n\n**Result:** success\n**Smoke source:** Smoke-Task\n",
            encoding="utf-8",
        )
        self.run_cmd(["stale", str(self.run_dir), "--review", "--test"])
        self.assertEqual(next_step.first_result(self.run_dir / "05-review-log.md", "Adversarial"), "pending")
        self.assertEqual(next_step.first_result(self.run_dir / "06-test-log.md"), "pending")
        self.assertEqual(next_step.field_in_file(self.run_dir / "06-test-log.md", "Smoke source"), "pending")

        card = self.run_dir / "00-run.md"
        lines = card_ops.set_field(card_ops.read_lines(card), "Pending parallel", "api-contract-review,db-design-review")
        card_ops.write_lines(card, lines)
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "Wait — pending parallel")
        self.run_cmd(["parallel", str(self.run_dir), "--retry", "api-contract-review", "--evidence", "Worker never launched"])
        self.assertEqual(next_step.evaluate(self.run_dir)["pending_parallel"], ["db-design-review"])
        self.run_cmd(["parallel", str(self.run_dir), "--retry", "db-design-review", "--evidence", "Worker never launched"])
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertEqual(card_ops.get_field(lines, "Pending parallel"), "none")

        self.run_cmd(["upgrade", str(self.run_dir), "--profile", "full"])
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertEqual(card_ops.get_field(lines, "Mode"), "full")
        self.assertIn("design-stale", card_ops.get_field(lines, "Stale flags") or "")

        self.run_cmd(["backloop", str(self.run_dir)])
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertIn("design-backloop", card_ops.get_field(lines, "Stale flags") or "")
        self.assertEqual(card_ops.get_field(lines, "Gate B settled after backloop"), "no")

    def test_format_compact_single_line(self):
        line = card_ops.format_compact({"ok": True, "action": "parallel", "pending_parallel": ["api", "db"]})
        self.assertEqual(line, "ok=parallel | pending_parallel=api,db")

    def test_prompt_snapshot_filters_defaults_and_maps_stages(self):
        self.run_cmd([
            "seed",
            str(self.run_dir),
            "--slug",
            "20261216-prompt",
            "--mode",
            "full",
            "--profile",
            "full",
            "--has",
            "no,yes,yes,no",
            "--ideation-confirmed",
            "Add endpoint and migration",
        ])
        out = self.run_cmd(["prompt", str(self.run_dir), "--next", "api|db"])
        self.assertEqual(out["skill"], "my-dev-flow-v4-design-review")
        self.assertEqual(
            out["open"],
            [
                "my-dev-flow-v4-design-review/stages/api-contract-review.md",
                "my-dev-flow-v4-design-review/stages/db-design-review.md",
            ],
        )
        self.assertNotIn("stale", out["snapshot"])
        compact = card_ops.format_compact(out)
        self.assertIn("Skill: my-dev-flow-v4-design-review", compact)
        self.assertNotIn("Context graph:", compact)
        targeted = self.run_cmd(["prompt", str(self.run_dir), "--next", "api-contract-review",
                                 "--context-graph", "Graphify /fixture/graph.json, current worktree"])
        self.assertIn("Context graph: Graphify /fixture/graph.json, current worktree", card_ops.format_compact(targeted))
        self.assertEqual(len(targeted["open"]), 1)
        self.assertNotIn("Active:", compact)
        merge_handoff = self.run_cmd(["prompt", str(self.run_dir), "--next", "merge"])
        self.assertIsNone(merge_handoff["context_graph"])

        self.write_results({"01-idea.md": "done", "03-design.md": "done", "06-test-log.md": "pending"})
        self.run_cmd(["scope", str(self.run_dir), "--owned", "src/a.py", "--baseline", "HEAD abc123"])
        design_handoff = self.run_cmd(["prompt", str(self.run_dir), "--next", "ideation"])
        self.assertEqual(design_handoff["evidence"], ["01-idea.md"])
        self.assertNotIn("baseline", design_handoff["snapshot"])
        build_handoff = self.run_cmd(["prompt", str(self.run_dir), "--next", "build"])
        self.assertEqual(build_handoff["evidence"], ["03-design.md", "06-test-log.md"])
        self.assertEqual(build_handoff["snapshot"]["owned_files"], "src/a.py")
        self.assertEqual(build_handoff["snapshot"]["baseline"], "HEAD abc123")

    def test_design_update_prompt_prioritizes_open_findings_and_indexes_large_inputs(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "design-update", "--mode", "full",
            "--profile", "full", "--has", "no,yes,yes,no",
        ])
        self.write_results({
            "03a-api-contract-review.md": "needs update",
            "03a-db-design-review.md": "clean",
            "04a-tdd-test-review.md": "needs more tests",
        })
        body = "Implementation detail " * 900
        (self.run_dir / "03-design.md").write_text(
            f"**Result:** done\n## API contract\n{body}\n", encoding="utf-8",
        )
        prompt = card_ops.format_compact(
            self.run_cmd(["prompt", str(self.run_dir), "--next", "design-update"])
        )
        self.assertIn(
            "Read findings first (relative to Run): 03a-api-contract-review.md, 04a-tdd-test-review.md",
            prompt,
        )
        self.assertIn("Evidence (relative to Run): 03a-db-design-review.md, 03-design.md", prompt)
        self.assertIn("Index only for missing coverage (03-design.md):", prompt)
        self.assertNotIn("Implementation detail", prompt)

    def test_rejected_tdd_plan_requires_repair_then_independent_review(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "fix-tdd-plan", "--mode", "simple",
            "--profile", "lite", "--has", "no,no,no,no",
            "--ideation-confirmed", "Show rounded amounts",
        ])
        self.write_results({
            "02b-grill.md": "frontier-empty", "03-design.md": "done", "03a-design-review-log.md": "clean",
            "04a-tdd-test-review.md": "needs more tests",
        })
        self.stamp_design_fixture()
        plan = self.run_dir / "04-tasks.md"
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "fix-tdd-plan")
        finish = ["finish", str(self.run_dir), "--stage", "fix-tdd-plan", "--route"]
        with self.assertRaises(SystemExit):
            self.run_cmd(finish)
        plan.write_text("## Planned tests\n\n- TC1 rounds a negative amount\n", encoding="utf-8")
        result = self.run_cmd(finish)
        self.assertEqual(result["route"]["next"], "design-verify-phase")
        self.write_results({"04a-tdd-test-review.md": "clean"})
        self.stamp_design_fixture()
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-b")

    def test_risk_gated_gate_b_allows_full_auto_when_low_risk_and_blocks_auth(self):
        self.run_cmd([
            "seed",
            str(self.run_dir),
            "--slug",
            "20261216-risk",
            "--mode",
            "full",
            "--profile",
            "full",
            "--has",
            "no,yes,no,no",
            "--ideation-confirmed",
            "Add non-breaking read API",
        ])
        self.write_results({
            "01a-gate-a.md": "ok", "02-skim.md": "done", "02-analysis.md": "done", "02b-grill.md": "frontier-empty",
            "03-design.md": "done", "03a-api-contract-review.md": "clean", "03a-design-review-log.md": "clean",
        })
        (self.run_dir / "03-design.md").write_text("**Result:** done\n**Confidence:** medium\n")
        self.stamp_design_fixture()
        out = self.run_cmd(["gate-b", str(self.run_dir), "--tier", "auto"])
        self.assertEqual(out["tier"], "auto")

        self.run_cmd(["has-flip", str(self.run_dir), "--auth", "yes"])
        self.write_results({"03a-design-review-log.md": "clean"})
        self.assertEqual(next_step.evaluate(self.run_dir)["gate_b_tier"], "blocking")
        for tier in ("auto", "async"):
            with self.subTest(tier=tier), self.assertRaises(SystemExit):
                self.run_cmd(["gate-b", str(self.run_dir), "--tier", tier])

    def test_gate_b_auto_renews_reviews_when_reviewed_inputs_change(self):
        run_dir = str(self.run_dir)
        self.run_cmd(["seed", run_dir, "--slug", "drift", "--mode", "simple", "--has", "no,no,no,no",
                      "--ideation-confirmed", "Fix rounding bug in tax helper"])
        self.write_results({"02b-grill.md": "frontier-empty", "03-design.md": "done",
                            "03a-design-review-log.md": "clean", "04a-tdd-test-review.md": "clean"})
        plan = self.run_dir / "04-tasks.md"
        plan.write_text("## Planned tests\n\n- T1 rounds the result\n")
        settle = ["gate-b", run_dir, "--tier", "auto"]
        design = self.run_dir / "03-design.md"
        for confidence in ("", "unknown", "low"):
            with self.subTest(confidence=confidence):
                design.write_text("**Result:** done\n" + (f"**Confidence:** {confidence}\n" if confidence else ""))
                self.assertEqual(next_step.evaluate(self.run_dir)["gate_b_tier"], "blocking")
                with self.assertRaisesRegex(SystemExit, "eligible Gate B"):
                    self.run_cmd(settle)
        design.write_text("**Result:** done\n**Confidence:** high\n")
        self.stamp_design_fixture()
        self.run_cmd(settle)
        out = self.run_cmd(["finish", run_dir, "--stage", "step-0", "--route", "--prompt"])
        self.assertEqual(out["route"]["next"], "build")
        self.assertNotIn("prompt", out)
        plan.write_text("## Planned tests\n\n- T1 rounds ties up\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-b-refresh")
        with self.assertRaisesRegex(SystemExit, "eligible Gate B"):
            self.run_cmd(settle)
        self.run_cmd(["backloop", run_dir])
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "design-update")
        self.run_cmd(["design-update-done", run_dir])
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "design-verify-phase")
        self.assertEqual(card_ops.read_first_result(self.run_dir / "04a-tdd-test-review.md"), "pending")

    def test_backloop_auto_requires_current_review_evidence_and_fresh_tdd_review(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261216-bl-auto", "--mode", "simple", "--profile", "lite",
            "--has", "no,no,no,no", "--ideation-confirmed", "Fix rounding bug in tax helper",
        ])
        self.write_results({
            "02b-grill.md": "frontier-empty", "03-design.md": "done", "03a-design-review-log.md": "clean",
            "04a-tdd-test-review.md": "clean",
        })
        (self.run_dir / "04-tasks.md").write_text("## Planned tests\n\n- Reject invalid inputs\n", encoding="utf-8")
        (self.run_dir / "03-design.md").write_text("**Result:** done\n**Confidence:** high\n")
        self.stamp_design_fixture()
        gate_b = ["gate-b", str(self.run_dir), "--tier", "auto"]
        self.run_cmd(gate_b)
        self.run_cmd(["backloop", str(self.run_dir)])
        self.run_cmd(["design-update-done", str(self.run_dir)])
        dispatch = self.run_cmd(["review-start", str(self.run_dir), "--stage", "design-verify-phase"])
        finish = ["finish", str(self.run_dir), "--stage", "design-verify-phase",
                  "--review-dispatch", dispatch["review_dispatch"], "--review-inputs", dispatch["review_inputs"],
                  "--backloop-evidence",
                  "03a-design-review-log.md#impact confirms acceptance criteria, contracts, and risk are unchanged"]
        with self.assertRaises(SystemExit):
            self.run_cmd(finish)
        self.write_results({"03a-design-review-log.md": "clean"})
        self.run_cmd(finish)
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "tdd-review")
        with self.assertRaises(SystemExit):
            self.run_cmd(gate_b)
        self.write_results({"04a-tdd-test-review.md": "clean"})
        self.stamp_design_fixture()
        self.assertEqual(next_step.evaluate(self.run_dir)["gate_b_tier"], "auto")
        self.run_cmd(gate_b)
        self.run_cmd(["backloop-clear", str(self.run_dir)])
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "build")

        self.run_cmd(["backloop", str(self.run_dir)])
        self.run_cmd(["design-update-done", str(self.run_dir)])
        self.write_results({"03a-design-review-log.md": "clean", "04a-tdd-test-review.md": "clean"})
        self.stamp_design_fixture()
        result = next_step.evaluate(self.run_dir)
        self.assertEqual((result["next"], result["gate_b_tier"]), ("gate-b", "blocking"))
        with self.assertRaises(SystemExit):
            self.run_cmd(gate_b)

    def test_async_gate_b_can_arm_after_veto_window(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261216-async", "--mode", "simple", "--profile", "lite",
            "--has", "no,no,no,no", "--ideation-confirmed", "Fix rounding bug in tax helper",
        ])
        self.write_results({"02b-grill.md": "frontier-empty", "03-design.md": "done", "03a-design-review-log.md": "clean"})
        (self.run_dir / "03-design.md").write_text("**Result:** done\n**Confidence:** high\n")
        self.stamp_design_fixture()
        card = self.run_dir / "00-run.md"
        lines = card_ops.set_field(card_ops.read_lines(card), "Status", "paused")
        lines = card_ops.set_field(lines, "Build armed", "pending async")
        card_ops.write_lines(card, lines)
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "Stop — stay paused")
        self.run_cmd(["gate-b", str(self.run_dir), "--tier", "async"])
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "build")
        (self.run_dir / "04-tasks.md").write_text("Updated owned scope\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-b-refresh")

    def test_finish_sync_merged_scope_lens_plan_and_clear_design(self):
        self.run_cmd([
            "seed",
            str(self.run_dir),
            "--slug",
            "20261216-ops",
            "--mode",
            "full",
            "--profile",
            "full",
            "--has",
            "no,yes,yes,no",
            "--ideation-confirmed",
            "Build API and DB endpoints",
        ])
        self.run_cmd(["upgrade", str(self.run_dir), "--profile", "full"])
        self.run_cmd(["stale", str(self.run_dir), "--clear-design"])
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertEqual(card_ops.get_field(lines, "Stale flags"), "none")

        self.run_cmd(["scope", str(self.run_dir), "--owned", "src/a.py,src/b.py", "--baseline", "abc123 (dirty:0)"])
        self.run_cmd(["lens-plan", str(self.run_dir), "--auto"])
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertEqual(card_ops.get_field(lines, "Owned files"), "src/a.py,src/b.py")
        self.assertEqual(card_ops.get_field(lines, "Lens plan"), "api, db")

        (self.run_dir / "05-review-log.md").write_text(
            "# Review\n\n## Adversarial\n**Result:** clean\n\n## Quality\n**Result:** clean\n\n## Merged\n**Result:** pending\n",
            encoding="utf-8",
        )
        revision = "tree:abc123"
        self.run_cmd(["verify", str(self.run_dir), "--result", "pass", "--revision", revision])
        for lens in ("api", "db"):
            (self.run_dir / f"05-lens-{lens}.md").write_text(
                f"**Lens:** {lens}\n**Result:** clean\n**Reviewed revision:** {revision}\n", encoding="utf-8",
            )
        out_fin = self.run_cmd(["finish", str(self.run_dir), "--stage", "lens-db", "--sync-merged", "--log", "lenses clean"])
        self.assertEqual(out_fin["merged"], "clean")
        self.assertEqual(next_step.first_result(self.run_dir / "05-review-log.md", "Merged"), "clean")

    def test_backloop_clear_and_verify_resets_merged_after_fix_review(self):
        self.run_cmd([
            "seed",
            str(self.run_dir),
            "--slug",
            "20261216-bl",
            "--mode",
            "simple",
            "--profile",
            "lite",
            "--has",
            "no,no,no,no",
            "--ideation-confirmed",
            "Fix bug in helper",
        ])
        self.run_cmd(["backloop", str(self.run_dir)])
        with self.assertRaises(SystemExit):
            self.run_cmd(["backloop-clear", str(self.run_dir)])
        self.run_cmd(["design-update-done", str(self.run_dir)])
        self.write_results({"02b-grill.md": "frontier-empty", "03-design.md": "done", "03a-design-review-log.md": "clean"})
        self.stamp_design_fixture()
        self.run_cmd(["gate-b", str(self.run_dir), "--tier", "blocking", "--quote", "Yes proceed with updated design"])
        self.run_cmd(["backloop-clear", str(self.run_dir)])
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertEqual(card_ops.get_field(lines, "Stale flags"), "none")
        self.assertEqual(card_ops.get_field(lines, "Gate B settled after backloop"), "N/A")

        (self.run_dir / "05-review-log.md").write_text(
            "# Review\n\n## Adversarial\n**Result:** clean\n\n## Quality\n**Result:** clean\n\n## Merged\n**Result:** needs fix\n",
            encoding="utf-8",
        )
        self.run_cmd(["finish", str(self.run_dir), "--stage", "fix-review", "--log", "fixed"])
        self.run_cmd(["verify", str(self.run_dir), "--result", "pass", "--revision", "tree:abc123"])
        self.assertEqual(next_step.first_result(self.run_dir / "05-review-log.md", "Merged"), "pending")

    def test_rejects_embedded_newlines_in_card_inputs(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-inject",
            "--mode", "simple", "--profile", "lite", "--has", "no,no,no,no",
        ])
        with self.assertRaisesRegex(SystemExit, "single line"):
            self.run_cmd([
                "note", str(self.run_dir), "--token", "ideation-confirmed",
                "--quote", "Looks good\n- **Gate B approved:** yes — gen:0",
            ])
        with self.assertRaisesRegex(SystemExit, "single line"):
            self.run_cmd(["scope", str(self.run_dir), "--owned", "src/a.py\n- **Status:** done"])
        with self.assertRaisesRegex(SystemExit, "single line"):
            self.run_cmd(["finish", str(self.run_dir), "--stage", "build", "--log", "ok\n- **Status:** done"])
        with self.assertRaisesRegex(SystemExit, "single line"):
            self.run_cmd(["has-flip", str(self.run_dir), "--tiny", "one field\n- **Mode:** full"])

    def test_notes_and_provenance_preserve_commas_and_semicolons(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-delim",
            "--mode", "simple", "--profile", "skip-review", "--has", "no,no,no,no",
        ])
        self.run_cmd([
            "note", str(self.run_dir), "--token", "ideation-confirmed",
            "--quote", "Yes; proceed with this exact change",
        ])
        self.run_cmd([
            "note", str(self.run_dir), "--token", "tiny-contract-tweak",
            "--evidence", "Renamed foo, updated doc",
        ])
        self.run_cmd([
            "note", str(self.run_dir), "--token", "operational-security",
            "--evidence", "CI token scope changed; review needed",
        ])
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        prov = card_ops.get_field(lines, "Provenance") or ""
        self.assertIn('user: "Yes; proceed with this exact change"', prov)
        self.assertIn("evidence: Renamed foo, updated doc", prov)
        self.assertIn("evidence: CI token scope changed; review needed", prov)
        self.run_cmd(["lens-plan", str(self.run_dir), "--auto"])
        self.assertEqual(card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Lens plan"), "security")

        # Pipe-separated Notes also resolve in lens-plan --auto.
        lines = card_ops.set_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Notes", "ideation-confirmed | performance-check")
        card_ops.write_lines(self.run_dir / "00-run.md", lines)
        self.run_cmd(["lens-plan", str(self.run_dir), "--auto"])
        self.assertEqual(card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Lens plan"), "perf")

    def test_upgrade_and_backloop_reset_last_verify_revision(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-revreset",
            "--mode", "simple", "--profile", "lite", "--has", "no,no,no,no",
            "--ideation-confirmed", "Update the helper output",
        ])
        self.run_cmd(["verify", str(self.run_dir), "--result", "pass", "--revision", "tree:oldrev"])
        self.assertEqual(card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Last verify revision"), "tree:oldrev")
        self.run_cmd(["backloop", str(self.run_dir)])
        self.assertEqual(card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Last verify revision"), "none")

        self.run_cmd(["verify", str(self.run_dir), "--result", "pass", "--revision", "tree:oldrev2"])
        self.run_cmd(["upgrade", str(self.run_dir), "--profile", "full"])
        self.assertEqual(card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Last verify revision"), "none")

    def test_revision_and_scope_discover_repo_and_preserve_build_baseline(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(self.run_dir), "config", "user.email", "test@example.com"], check=True)
        subprocess.run(["git", "-C", str(self.run_dir), "config", "user.name", "Test"], check=True)
        src = self.run_dir / "app.py"
        src.write_text("v = 1\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(self.run_dir), "add", "app.py"], check=True)
        subprocess.run(["git", "-C", str(self.run_dir), "commit", "--quiet", "-m", "init"], check=True)

        wf = self.run_dir / ".my-docs" / "workflow" / "run"
        self.run_cmd([
            "seed", str(wf), "--slug", "20261219-scope",
            "--mode", "simple", "--profile", "lite", "--has", "no,no,no,no",
        ])
        rev_out = self.run_cmd(["revision", str(wf)])
        self.assertTrue(rev_out["revision"].startswith("worktree:"))

        local_notes = self.run_dir / "local notes.txt"
        local_notes.write_text("pre-existing\n", encoding="utf-8")
        first = self.run_cmd(["scope", str(wf), "--owned", "app.py", "--git-baseline"])["baseline"]
        self.assertIn("rev:", first)
        src.write_text("v = 2\n", encoding="utf-8")
        second = self.run_cmd(["scope", str(wf), "--owned", "app.py", "--git-baseline"])["baseline"]
        self.assertNotEqual(first, second)
        lines = card_ops.read_lines(wf / "00-run.md")
        self.assertEqual(card_ops.get_field(lines, "Build baseline"), first)
        self.assertEqual(card_ops.get_field(lines, "Pre-dispatch baseline"), second)
        subprocess.run(["git", "-C", str(self.run_dir), "add", "--", "app.py"], check=True)
        other = self.run_dir / "worker.txt"
        other.write_text("added during dispatch\n", encoding="utf-8")
        dispatch = self.run_cmd(["scope", str(wf), "--compare", "dispatch"])
        self.assertEqual(dispatch["index_changed"], ["app.py"])
        self.assertEqual(dispatch["worktree_changed"], ["worker.txt"])
        self.assertEqual(dispatch["out_of_scope"], ["worker.txt"])
        verify = ["verify", str(wf), "--result", "pass", "--scope-compare", "dispatch", "--revision"]
        with self.assertRaisesRegex(SystemExit, "worker.txt"):
            self.run_cmd([*verify, dispatch["revision"]])
        build = self.run_cmd(["scope", str(wf), "--compare", "build"])
        self.assertEqual(build["worktree_changed"], ["app.py", "worker.txt"])
        other.unlink()
        revision = self.run_cmd(["revision", str(wf)])["revision"]
        with patch.object(card_ops, "worktree_entries", wraps=card_ops.worktree_entries) as entries:
            self.run_cmd([*verify, revision])
        self.assertEqual(entries.call_count, 1)

    def test_design_update_reuses_only_a_matching_review_receipt(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "design-receipt", "--mode", "full",
            "--profile", "full", "--has", "no,yes,yes,no",
        ])
        self.write_results({"03-design.md": "done", "03a-api-contract-review.md": "needs update"})
        card = self.run_dir / "00-run.md"
        card.write_text(card.read_text().replace("- **Design review receipts:** {}\n", ""))
        db = self.run_dir / "03a-db-design-review.md"
        inputs = self.run_cmd(["review-inputs", str(self.run_dir)])["review_inputs"]
        self.assertTrue(inputs)
        db.write_text("**Result:** clean\n", encoding="utf-8")
        finish = ["finish", str(self.run_dir), "--stage", "db-design-review", "--review-inputs", inputs]
        self.run_cmd(finish)
        update = ["design-update-done", str(self.run_dir), "--delta", "API-2 → client contract and T-API-2"]
        self.assertEqual(self.run_cmd(update)["retained"], [db.name])
        prompt = self.run_cmd(["prompt", str(self.run_dir), "--next", "api-contract-review"])
        self.assertIn("Design delta: API-2", card_ops.format_compact(prompt))

        (self.run_dir / "04-tasks.md").write_text("## Planned tests\n\n- T-API-2\n", encoding="utf-8")
        self.assertEqual(self.run_cmd(update)["retained"], [])
        self.assertEqual(card_ops.read_first_result(db), "pending")
        db.write_text("**Result:** clean\n", encoding="utf-8")
        self.assertEqual(self.run_cmd(finish)["stale_review"], db.name)
        self.assertEqual(card_ops.read_first_result(db), "pending")

    def test_finish_guards_clear_stale_flags_and_not_run_clears_attempt(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-guards",
            "--mode", "full", "--profile", "lite", "--has", "no,no,no,no",
            "--ideation-confirmed", "Implement guarded finish", "--endpoint", "delivery",
        ])
        self.run_cmd(["upgrade", str(self.run_dir), "--profile", "lite"])
        with self.assertRaisesRegex(SystemExit, "design-stale"):
            self.run_cmd(["finish", str(self.run_dir), "--stage", "design", "--clear-design-stale"])
        self.write_results({"03-design.md": "done"})
        self.run_cmd(["finish", str(self.run_dir), "--stage", "design", "--clear-design-stale"])

        self.run_cmd(["stale", str(self.run_dir), "--review", "--test"])
        with self.assertRaisesRegex(SystemExit, "review-stale"):
            self.run_cmd(["finish", str(self.run_dir), "--stage", "code-review-phase", "--clear-review-stale"])
        with self.assertRaisesRegex(SystemExit, "test-stale"):
            self.run_cmd(["finish", str(self.run_dir), "--stage", "test-lite", "--clear-test-stale"])

        revision = "worktree:fixture-guards"
        self.run_cmd(["verify", str(self.run_dir), "--result", "pass", "--revision", revision])
        verified_at = card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Last verify-pass at")
        self.write_clean_review(self.run_dir)
        (self.run_dir / "06-test-log.md").write_text(
            f"**Result:** success\n**Test path last run:** lite\n**Updated:** {verified_at}\n**Verified revision:** {revision}\n",
            encoding="utf-8",
        )
        self.run_cmd([
            "finish", str(self.run_dir), "--stage", "test-lite",
            "--clear-review-stale", "--clear-test-stale",
        ])
        self.assertEqual(card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Stale flags"), "none")

        self.run_cmd([
            "gate-c", str(self.run_dir), "--actions", "pr",
            "--target", "pr=origin feat -> main", "--revision", revision,
            "--quote", "Yes open the PR now",
        ])
        attempt = self.run_cmd([
            "gate-c-start", str(self.run_dir), "--action", "pr",
            "--target", "origin feat -> main", "--revision", revision, "--source-commit", FIXTURE_COMMIT,
        ])["attempt"]
        self.run_cmd([
            "gate-c-result", str(self.run_dir), "--action", "pr", "--attempt", attempt,
            "--result", "not-run", "--evidence", "Confirmed no PR exists on origin",
        ])
        fields, _ = next_step.parse_card("\n".join(card_ops.read_lines(self.run_dir / "00-run.md")))
        entry = next_step.gate_c_ledger(fields)["pr"]
        self.assertEqual(entry["state"], "pending")
        self.assertNotIn("attempt", entry)

    def test_prompt_includes_lens_files_for_merge_findings_and_verify_revision(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-prompt2",
            "--mode", "simple", "--profile", "lite", "--has", "no,yes,yes,no",
        ])
        self.run_cmd(["verify", str(self.run_dir), "--result", "pass", "--revision", "tree:rev42"])
        (self.run_dir / "04-tasks.md").write_text("# Tasks\n", encoding="utf-8")
        (self.run_dir / "05-review-log.md").write_text("# Review\n", encoding="utf-8")
        (self.run_dir / "05-lens-api.md").write_text("# API\n", encoding="utf-8")
        (self.run_dir / "05-lens-db.md").write_text("# DB\n", encoding="utf-8")
        mf = self.run_cmd(["prompt", str(self.run_dir), "--next", "merge-findings"])
        self.assertEqual(mf["evidence"], ["05-review-log.md", "05-lens-api.md", "05-lens-db.md"])
        tl = self.run_cmd(["prompt", str(self.run_dir), "--next", "test-lite"])
        self.assertEqual(tl["snapshot"]["verify_revision"], "tree:rev42")

    def test_atomic_writes_on_artifact_reset(self):
        review_log = self.run_dir / "05-review-log.md"
        review_log.write_text("**Result:** clean\n", encoding="utf-8")
        with patch.object(card_ops.os, "replace", side_effect=OSError("disk interrupted")):
            with self.assertRaisesRegex(OSError, "disk interrupted"):
                card_ops.reset_result_in_file(review_log, "pending")
        self.assertEqual(review_log.read_text(encoding="utf-8"), "**Result:** clean\n")

    def test_note_dedupes_prefixed_entries_and_caps_verify_attempts(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-dedup",
            "--mode", "simple", "--profile", "lite", "--has", "no,no,no,no",
        ])
        self.run_cmd(["note", str(self.run_dir), "--token", "tiny-contract-tweak", "--evidence", "old reason"])
        self.run_cmd(["note", str(self.run_dir), "--token", "tiny-contract-tweak", "--evidence", "new reason"])
        notes = card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Notes") or ""
        self.assertEqual(notes.count("tiny-contract-tweak"), 1)
        self.assertIn("new reason", notes)

        for _ in range(4):
            self.run_cmd(["verify", str(self.run_dir), "--result", "fail"])
        self.assertEqual(card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Verify attempts"), "3")

    def test_finish_validates_stage_and_author_families(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-stageval",
            "--mode", "simple", "--profile", "lite", "--has", "no,no,no,no",
        ])
        with self.assertRaisesRegex(SystemExit, "Unknown --stage"):
            self.run_cmd(["finish", str(self.run_dir), "--stage", "biuld"])
        with self.assertRaisesRegex(SystemExit, "must not contain"):
            self.run_cmd(["finish", str(self.run_dir), "--stage", "build", "--author-code", "Gemini | Flash"])
        self.run_cmd(["finish", str(self.run_dir), "--stage", "lens-api|lens-security"])
        self.assertEqual(
            card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Last stage"),
            "lens-api|lens-security",
        )

    def test_gate_c_lowercases_target_action_and_requires_revision(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-gc-case",
            "--mode", "simple", "--profile", "lite", "--has", "no,no,no,no", "--endpoint", "delivery",
        ])
        revision = "tree:revcase"
        self.run_cmd(["verify", str(self.run_dir), "--result", "pass", "--revision", revision])
        verified_at = card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Last verify-pass at")
        self.write_clean_review(self.run_dir)
        (self.run_dir / "06-test-log.md").write_text(
            f"**Result:** success\n**Test path last run:** lite\n**Updated:** {verified_at}\n**Verified revision:** {revision}\n",
            encoding="utf-8",
        )
        self.run_cmd([
            "gate-c", str(self.run_dir), "--actions", "PR",
            "--target", "PR=origin feat -> main", "--revision", revision,
            "--quote", "Yes open the PR now",
        ])
        self.assertEqual(card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Gate C approved"), "pr")

        # Legacy card missing Last verify revision raises clean SystemExit instead of KeyError.
        lines = [l for l in card_ops.read_lines(self.run_dir / "00-run.md") if not l.startswith("- **Last verify revision:**")]
        card_ops.write_lines(self.run_dir / "00-run.md", lines)
        with self.assertRaisesRegex(SystemExit, "tested revision"):
            self.run_cmd([
                "gate-c", str(self.run_dir), "--actions", "pr",
                "--target", "pr=origin feat -> main", "--revision", revision,
                "--quote", "Yes open the PR now",
            ])

    def test_discover_repo_root_fails_closed_outside_git(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-nogit",
            "--mode", "simple", "--profile", "lite", "--has", "no,no,no,no",
        ])
        with self.assertRaisesRegex(SystemExit, "--repo-root"):
            self.run_cmd(["revision", str(self.run_dir)])
        with self.assertRaisesRegex(SystemExit, "--repo-root"):
            self.run_cmd(["scope", str(self.run_dir), "--git-baseline"])

    def test_finish_route_emits_next_and_prompt_in_one_call(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-route",
            "--mode", "simple", "--profile", "lite", "--has", "no,no,no,no",
            "--ideation-confirmed", "Fix formatting bug in helper",
        ])
        args = ["finish", str(self.run_dir), "--stage", "step-0", "--route", "--log", "ready"]
        self.assertNotIn("prompt", self.run_cmd(args))
        out = self.run_cmd([*args, "--prompt"])
        self.assertEqual(out["route"]["next"], "design-phase")
        self.assertIn("Skill: my-dev-flow-v4-design", out["prompt"])
        compact = card_ops.format_compact(out)
        self.assertIn("ok=finish", compact)
        self.assertIn("next=design-phase", compact)
        self.assertIn("Open:", compact)

    def test_risk_tiered_gate_c_auto_and_batch_forbids_merge_and_nondraft_pr(self):
        self.run_cmd([
            "seed", str(self.run_dir), "--slug", "20261219-gc-auto",
            "--mode", "simple", "--profile", "lite", "--has", "no,no,no,no", "--endpoint", "delivery",
            "--delivery-actions", "commit,push,pr", "--quote", "Commit and push this branch, then open a draft PR.",
        ])
        (self.run_dir / "03-design.md").write_text("**Result:** done\n**Confidence:** high\n")
        revision = "tree:auto123"
        self.run_cmd(["verify", str(self.run_dir), "--result", "pass", "--revision", revision])
        verified_at = card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Last verify-pass at")
        self.write_clean_review(self.run_dir)
        (self.run_dir / "06-test-log.md").write_text(
            f"**Result:** success\n**Test path last run:** lite\n**Updated:** {verified_at}\n**Verified revision:** {revision}\n",
            encoding="utf-8",
        )
        self.assertEqual(next_step.evaluate(self.run_dir)["gate_c_tier"], "auto")

        # Auto forbids merge and non-draft PRs.
        with self.assertRaisesRegex(SystemExit, "never allows 'merge'"):
            self.run_cmd([
                "gate-c", str(self.run_dir), "--tier", "auto", "--actions", "commit,merge",
                "--target", "commit=feat", "--target", "merge=origin main",
                "--revision", revision, "--evidence", "high confidence tests green",
            ])
        with self.assertRaisesRegex(SystemExit, "draft"):
            self.run_cmd([
                "gate-c", str(self.run_dir), "--tier", "auto", "--actions", "pr",
                "--target", "pr=origin feat -> main",
                "--revision", revision, "--evidence", "high confidence tests green",
            ])
        with self.assertRaisesRegex(SystemExit, "draft PR"):
            self.run_cmd([
                "gate-c", str(self.run_dir), "--tier", "auto", "--actions", "pr",
                "--target", 'pr={"repo":"repo","head":"draft-feature","base":"main","draft":false}',
                "--revision", revision, "--evidence", "high confidence tests green",
            ])

        # Eligible auto batch succeeds and emits gate_c_batch in order.
        self.run_cmd([
            "gate-c", str(self.run_dir), "--tier", "auto", "--actions", "commit,push,pr",
            "--target", 'commit={"repo":"repo","branch":"feature/fix","default_branch":"main"}',
            "--target", 'push={"repo":"repo","remote":"origin","ref":"refs/heads/feature/fix","default_ref":"refs/heads/main"}',
            "--target", 'pr={"repo":"repo","head":"feature/fix","base":"main","draft":true}',
            "--revision", revision,
            "--evidence", "Confidence high; lite suite and reviews clean",
        ])
        route = next_step.evaluate(self.run_dir)
        self.assertEqual(route["next"], "merge")
        self.assertEqual([item["action"] for item in route["gate_c_batch"]], ["commit", "push", "pr"])
        self.assertEqual(route["validation_errors"], [])

    def test_gate_c_requires_recorded_actions_and_targets_across_resume(self):
        run_dir = str(self.run_dir)
        self.run_cmd(["seed", run_dir, "--slug", "delivery-intent", "--mode", "simple", "--has", "no,no,no,no",
                      "--endpoint", "delivery"])
        revision = "tree:intent123"
        self.run_cmd(["verify", run_dir, "--result", "pass", "--revision", revision])
        self.write_clean_review(self.run_dir)
        verified_at = card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Last verify-pass at")
        (self.run_dir / "06-test-log.md").write_text(
            f"**Result:** success\n**Test path last run:** lite\n**Updated:** {verified_at}\n**Verified revision:** {revision}\n"
        )
        commit = 'commit={"repo":"repo","branch":"feature/fix","default_branch":"main"}'
        approve = ["gate-c", run_dir, "--tier", "auto", "--revision", revision, "--evidence", "fixture checks pass"]
        requested_commit = ["--actions", "commit", "--target", commit]
        design = self.run_dir / "03-design.md"
        design.write_text("**Result:** done\n**Confidence:** high\n")
        with self.assertRaisesRegex(SystemExit, "recorded user delivery intent"):
            self.run_cmd([*approve, *requested_commit])
        self.run_cmd(["request-delivery", run_dir, "--delivery-actions", "commit",
                      "--delivery-target", 'commit={"branch":"feature/fix"}',
                      "--quote", "Please create a local commit on feature/fix only."])
        with self.assertRaisesRegex(SystemExit, "outside recorded user delivery intent"):
            self.run_cmd([*approve, "--actions", "push", "--target",
                          'push={"repo":"repo","remote":"origin","ref":"refs/heads/feature/fix","default_ref":"refs/heads/main"}'])
        with self.assertRaisesRegex(SystemExit, "outside recorded user delivery intent"):
            self.run_cmd([*approve, "--actions", "commit", "--target", commit.replace("feature/fix", "feature/other")])
        for confidence in ("", "unknown", "low"):
            with self.subTest(confidence=confidence):
                design.write_text("**Result:** done\n" + (f"**Confidence:** {confidence}\n" if confidence else ""))
                with self.assertRaisesRegex(SystemExit, "auto is not eligible"):
                    self.run_cmd([*approve, *requested_commit])
        design.write_text("**Result:** done\n**Confidence:** medium\n")
        self.run_cmd([*approve, *requested_commit])
        self.assertEqual(next_step.evaluate(self.run_dir)["gate_c_action"], "commit")
        self.run_cmd(["request-delivery", run_dir, "--delivery-actions", "commit",
                      "--delivery-target", 'commit={"branch":"feature/other"}',
                      "--quote", "Use feature/other for the local commit."])
        with self.assertRaisesRegex(SystemExit, "not ready"):
            self.run_cmd(["gate-c-start", run_dir, "--action", "commit", "--target", commit, "--revision", revision])
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-c")

    def test_short_gate_b_reply_is_bound_to_reviewed_artifacts(self):
        self.run_cmd(["seed", str(self.run_dir), "--slug", "approval", "--mode", "simple",
                      "--profile", "lite", "--has", "no,no,no,yes",
                      "--ideation-confirmed", "Require authentication"])
        self.write_results({"02b-grill.md": "frontier-empty", "03-design.md": "done",
                            "03a-design-review-log.md": "clean"})
        self.stamp_design_fixture()
        command = ["gate-b", str(self.run_dir), "--tier", "blocking"]
        prepare = [*command, "--request", "Approve the reviewed sign-in design?"]
        request_id = self.run_cmd(prepare)["request_id"]
        self.assertEqual(self.run_cmd(prepare)["request_id"], request_id)
        self.assertEqual(next_step.evaluate(self.run_dir)["approval_request"]["id"], request_id)
        reply = [*command, "--request-id", request_id, "--quote", "yes"]
        design = self.run_dir / "03-design.md"
        design.write_text("**Result:** done\nUpdated design\n")
        self.stamp_design_fixture()
        with self.assertRaisesRegex(SystemExit, "scope changed"):
            self.run_cmd(reply)
        request_id = self.run_cmd(prepare)["request_id"]
        self.run_cmd([*command, "--request-id", request_id, "--quote", "yes"])
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "build")
        self.assertIn('"reply": "yes"', (self.run_dir / "00-run.md").read_text())
        design.write_text("**Result:** done\nNew scope\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-b-refresh")

    def test_finish_api_db_validates_both_receipts_in_one_snapshot(self):
        subprocess.run(["git", "init", "--quiet", str(self.run_dir)], check=True)
        workflow = self.run_dir / ".my-docs" / "workflow" / "batch"
        self.seed_api_db_reviews(workflow)
        card = workflow / "00-run.md"
        source = self.run_dir / "source.txt"
        source.write_text("original\n")
        stages = "api-contract-review,db-design-review"
        inputs = self.run_cmd(["review-inputs", str(workflow)])["review_inputs"]
        def start_batch():
            self.run_cmd(["parallel", str(workflow), "--set", stages, "--review-inputs", inputs])
            self.run_cmd(["parallel", str(workflow), "--worker", "api-contract-review=worker-api"])
            self.run_cmd(["parallel", str(workflow), "--worker", "db-design-review=worker-db"])

        start_batch()
        verdicts = ["03a-api-contract-review.md", "03a-db-design-review.md"]
        for name in verdicts:
            (workflow / name).write_text("**Result:** clean\n")
        command = ["finish", str(workflow), "--stage", "api|db", "--parallel-done", stages,
                   "--review-inputs", inputs, "--parallel-worker", "api-contract-review=worker-api",
                   "--parallel-worker", "db-design-review=worker-db"]
        with patch.object(card_ops, "worktree_entries", wraps=card_ops.worktree_entries) as entries:
            self.run_cmd(command)
        self.assertEqual(entries.call_count, 1)
        lines = card_ops.read_lines(card)
        self.assertEqual(card_ops.get_field(lines, "Pending parallel"), "none")
        for name in verdicts:
            self.assertTrue(card_ops.get_field(lines, f"Reviewed {pathlib.Path(name).stem}").startswith(inputs))
        for name in verdicts:
            (workflow / name).write_text("**Result:** pending\n")
        start_batch()
        for name in verdicts:
            (workflow / name).write_text("**Result:** clean\n")
        source.write_text("changed\n")
        self.run_cmd(command)
        self.assertTrue(all(card_ops.read_first_result(workflow / name) == "pending" for name in verdicts))

    def test_gate_c_short_reply_and_pr_endpoint_are_durable(self):
        self.run_cmd(["seed", str(self.run_dir), "--slug", "pr-only", "--mode", "simple",
                      "--profile", "lite", "--has", "no,no,no,no", "--endpoint", "delivery",
                      "--delivery-actions", "pr", "--quote", "Open the pull request and stop."])
        self.preflight(lambda command, *args: self.run_cmd([command, str(self.run_dir), *args]))
        revision = "worktree:fixture-pr-only"
        self.run_cmd(["verify", str(self.run_dir), "--result", "pass", "--revision", revision])
        updated = card_ops.get_field(card_ops.read_lines(self.run_dir / "00-run.md"), "Last verify-pass at")
        self.write_clean_review(self.run_dir)
        log = self.run_dir / "06-test-log.md"
        summary = f"**Result:** success\n**Test path last run:** lite\n**Updated:** {updated}\n**Verified revision:** {revision}\n"
        plan = self.run_dir / "04-tasks.md"
        plan.write_text("## Planned tests\n- T1 verifies invoices\n")
        digest = self.run_cmd(["check-inputs", str(self.run_dir), "--environment", "fixture"])["checks"]["T1"]
        receipt = ("## Acceptance evidence\n| Case | Required | Procedure | Red | Outcome | Inputs | Environment | Revision | Ref | Plan |\n"
                   "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
                   f"| T1 | yes | pytest | seen | PASS: expected invoice output | invoice | fixture | {revision} | suite run 1 | {digest} |\n")
        log.write_text(summary + receipt)
        target = {"repo": "example/project", "head": "feature/pr-only", "base": "main", "draft": False}
        common = ["gate-c", str(self.run_dir), "--actions", "pr", "--revision", revision, "--finish-at", "pr"]
        command = [*common, "--target", f"pr={json.dumps(target)}"]
        request_id = self.run_cmd([*command, "--request", "Open the feature/pr-only PR into main and stop?"])["request_id"]
        self.assertEqual(next_step.evaluate(self.run_dir)["approval_request"]["id"], request_id)
        reply = ["--request-id", request_id, "--quote", "Yes."]
        with self.assertRaisesRegex(SystemExit, "scope changed"):
            self.run_cmd([*common, "--target", f"pr={json.dumps({**target, 'base': 'release'})}", *reply])
        self.run_cmd([*command, *reply])
        start = ["gate-c-start", str(self.run_dir), "--action", "pr", "--revision", revision,
                 "--target", json.dumps(target), "--source-commit", FIXTURE_COMMIT]
        plan.write_text("## Planned tests\n- T1 verifies changed expectations\n")
        with self.assertRaisesRegex(SystemExit, "Acceptance evidence unpaid"):
            self.run_cmd(start)
        plan.write_text("## Planned tests\n- T1 verifies invoices\n")
        log.write_text(summary)
        with self.assertRaisesRegex(SystemExit, "Acceptance evidence unpaid"):
            self.run_cmd(start)
        log.write_text(summary + receipt)
        attempt = self.run_cmd(start)["attempt"]
        transport = Mock()
        transport.create_pr.return_value = "PR #8"
        transport.create_pr(target, FIXTURE_COMMIT)  # Side effect succeeds, but the worker reply is lost.
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-c-reconcile")
        with self.assertRaisesRegex(SystemExit, "not ready"):
            self.run_cmd(start)
        transport.find_pr.return_value = "PR #8"
        recovered = transport.find_pr(target, FIXTURE_COMMIT)
        receipt_command = ["gate-c-result", str(self.run_dir), "--action", "pr", "--attempt", attempt,
                               "--result", "success", "--evidence", recovered, "--route",
                               "--source-commit", FIXTURE_COMMIT]
        with self.assertRaisesRegex(SystemExit, "effective worker-model metadata"):
            self.run_cmd(receipt_command)
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-c-reconcile")
        result = self.run_cmd([*receipt_command, "--reconciled", "Provider confirms exact head and PR #8"])
        self.assertEqual(result["route"]["next"], "Stop")
        transport.create_pr.assert_called_once_with(target, FIXTURE_COMMIT)
        self.assertEqual(next_step.evaluate(self.run_dir)["reason"], "Status is 'done'")
        with self.assertRaisesRegex(SystemExit, "not ready"):
            self.run_cmd(start)

    def test_git_commit_revision_requires_current_clean_worktree(self):
        def git(*args):
            return subprocess.run(["git", "-C", str(self.run_dir), *args], check=True, capture_output=True, text=True).stdout.strip()
        git("init", "--quiet")
        workflow = self.run_dir / ".my-docs" / "workflow" / "run"
        workflow.mkdir(parents=True)
        source = self.run_dir / "test.txt"
        source.write_text("tested\n")
        git("add", "test.txt")
        git("-c", "user.name=Tests", "-c", "user.email=tests@example.invalid", "commit", "-qm", "test")
        revision = git("rev-parse", "HEAD")
        self.run_cmd(["seed", str(workflow), "--slug", "revision", "--mode", "simple", "--profile", "lite"])
        verify = ["verify", str(workflow), "--result", "pass", "--revision"]
        self.run_cmd([*verify, revision])
        source.write_text("changed\n")
        with self.assertRaisesRegex(SystemExit, "Working tree differs"):
            self.run_cmd([*verify, revision])
        with self.assertRaisesRegex(SystemExit, "Unsupported tested revision"):
            self.run_cmd([*verify, "unresolved-revision"])


if __name__ == "__main__":
    unittest.main()
