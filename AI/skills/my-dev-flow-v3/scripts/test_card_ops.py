"""Unit tests for my-dev-flow-v3 scripts/card-ops.py."""

import argparse
import importlib.util
import pathlib
import tempfile
import unittest


def load_mod(name: str, filename: str):
    path = pathlib.Path(__file__).with_name(filename)
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


card_ops = load_mod("card_ops", "card-ops.py")
next_step = load_mod("next_step", "next-step.py")


class CardOpsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, argv: list[str]):
        parser = card_ops.build_parser()
        args = parser.parse_args(argv)
        return args.func(args)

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
        (self.run_dir / "03-design.md").write_text("# Design\n\n**Result:** done\n", encoding="utf-8")
        (self.run_dir / "03a-design-review-log.md").write_text("# DR\n\n**Result:** clean\n", encoding="utf-8")
        (self.run_dir / "04-tasks.md").write_text("# Tasks\n\n## Planned tests\n\nN/A\n", encoding="utf-8")
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        lines = card_ops.add_note_token(lines, "grill-skip")
        lines = card_ops.add_provenance(lines, "grill-skip", 'user: "Skip grill for small bugfix"')
        card_ops.write_lines(self.run_dir / "00-run.md", lines)

        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-b")
        self.run_cmd(["gate-b", str(self.run_dir), "--tier", "auto"])
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "build")

        # Verify fail increments attempts, verify pass stamps ISO timestamp and settle-gen
        self.run_cmd(["verify", str(self.run_dir), "--result", "fail"])
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertEqual(card_ops.get_field(lines, "Verify attempts"), "1")

        self.run_cmd(["verify", str(self.run_dir), "--result", "pass"])
        res_post = next_step.evaluate(self.run_dir)
        self.assertEqual(res_post["phase"], "post-build")
        self.assertEqual(res_post["next"], "code-review-phase")
        self.assertEqual(res_post["validation_errors"], [])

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
        (self.run_dir / "03a-design-review-log.md").write_text("# DR\n\n**Result:** clean\n", encoding="utf-8")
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

        self.run_cmd(["parallel", str(self.run_dir), "--set", "api-contract-review,db-design-review"])
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "Wait — pending parallel")
        self.run_cmd(["parallel", str(self.run_dir), "--done", "api-contract-review"])
        self.assertEqual(next_step.evaluate(self.run_dir)["pending_parallel"], ["db-design-review"])
        self.run_cmd(["parallel", str(self.run_dir), "--done", "db-design-review"])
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
        self.assertEqual(out["skill"], "my-dev-flow-v3-design-review")
        self.assertEqual(
            out["open"],
            [
                "my-dev-flow-v3-design-review/stages/api-contract-review.md",
                "my-dev-flow-v3-design-review/stages/db-design-review.md",
            ],
        )
        self.assertNotIn("stale", out["snapshot"])
        compact = card_ops.format_compact(out)
        self.assertIn("Skill: my-dev-flow-v3-design-review", compact)
        self.assertIn("Active: notes=ideation-confirmed", compact)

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
        out = self.run_cmd(["gate-b", str(self.run_dir), "--tier", "auto"])
        self.assertEqual(out["tier"], "auto")

        self.run_cmd(["has-flip", str(self.run_dir), "--auth", "yes"])
        with self.assertRaises(SystemExit):
            self.run_cmd(["gate-b", str(self.run_dir), "--tier", "auto"])

    def test_finish_sync_merged_scope_lens_plan_gate_c_and_clear_design(self):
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
        (self.run_dir / "05-lens-api.md").write_text("# Lens\n\n**Lens:** api\n**Result:** clean\n", encoding="utf-8")
        (self.run_dir / "05-lens-db.md").write_text("# Lens\n\n**Lens:** db\n**Result:** clean\n", encoding="utf-8")
        out_fin = self.run_cmd(["finish", str(self.run_dir), "--stage", "lens-db", "--sync-merged", "--log", "lenses clean"])
        self.assertEqual(out_fin["merged"], "clean")
        self.assertEqual(next_step.first_result(self.run_dir / "05-review-log.md", "Merged"), "clean")

        self.run_cmd(["gate-c", str(self.run_dir), "--actions", "commit,push,pr,merge", "--quote", "Yes commit push PR and merge now"])
        self.run_cmd(["finish", str(self.run_dir), "--stage", "merge", "--status", "done", "--log", "merged PR"])
        lines = card_ops.read_lines(self.run_dir / "00-run.md")
        self.assertEqual(card_ops.get_field(lines, "Status"), "done")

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
        self.run_cmd(["verify", str(self.run_dir), "--result", "pass"])
        self.assertEqual(next_step.first_result(self.run_dir / "05-review-log.md", "Merged"), "pending")


if __name__ == "__main__":
    unittest.main()
