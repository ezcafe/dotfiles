"""Unit tests for my-dev-flow-v4 scripts/next-step.py."""

import importlib.util
import pathlib
import subprocess
import sys
import tempfile
import unittest


SCRIPT_PATH = pathlib.Path(__file__).with_name("next-step.py")
SPEC = importlib.util.spec_from_file_location("next_step", SCRIPT_PATH)
assert SPEC and SPEC.loader
next_step = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(next_step)


class NextStepTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, content: str):
        (self.run_dir / name).write_text(content, encoding="utf-8")

    def base_card(self, **overrides: str) -> str:
        data = {
            "Slug": "20261215-demo",
            "Mode": "simple",
            "Review profile": "lite",
            "Run endpoint": "delivery",
            "Has UI / API / DB / auth/PII/schema": "no | no | no | no",
            "Status": "running",
            "Last stage": "step-0",
            "Next": "ideation",
            "Gate B settle gen": "0",
            "Gate B approved": "none",
            "Build armed": "none",
            "Gate B settled after backloop": "N/A",
            "Gate C approved": "none",
            "Last Verify": "pending",
            "Last verify-pass at": "none",
            "Last verify revision": "tree:abc123",
            "Last verify settle-gen": "none",
            "Verify attempts": "0",
            "Round": "0",
            "Lens plan": "none",
            "Pending parallel": "none",
            "Stale flags": "none",
            "Notes": "none",
            "Provenance": "none",
            "Test path last run": "none",
        }
        data.update(overrides)
        lines = ["# Run card", ""] + [f"- **{k}:** {v}" for k, v in data.items()] + ["", "## Run log", "- **06:00** · seed"]
        return "\n".join(lines) + "\n"

    def gate_b_revision(self) -> str:
        fields, _ = next_step.parse_card(self.base_card())
        return next_step.gate_b_design_revision(self.run_dir, fields)

    def test_ideation_unpaid_first(self):
        self.write("00-run.md", self.base_card())
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["phase"], "pre-build")
        self.assertEqual(res["next"], "ideation")

    def test_simple_cold_start_goes_to_design_phase(self):
        self.write(
            "00-run.md",
            self.base_card(
                Notes="ideation-confirmed",
                Provenance='ideation-confirmed — user: "Yes build the tax helper"',
            ),
        )
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "design-phase")

    def test_bundled_design_review_requires_eligible_scope_and_both_verdicts(self):
        fields = {
            "Has UI / API / DB / auth/PII/schema": "no | yes | yes | no",
            "Notes": "ideation-confirmed",
            "Provenance": 'ideation-confirmed — user: "Add an invoice field"',
        }
        self.write("00-run.md", self.base_card(Mode="full", **fields))
        for name, result in (("01a-gate-a.md", "ok"), ("02-skim.md", "done"),
                             ("02-analysis.md", "done"), ("02b-grill.md", "frontier-empty")):
            self.write(name, f"**Result:** {result}\n")
        self.write("03-design.md", "**Result:** done\n**Confidence:** high\n**Design review scope:** bundled\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "design-review-bundled")
        self.write("03a-design-review-log.md", "**Result:** pending\n**Review scope:** isolated\n")
        parallel = next_step.evaluate(self.run_dir)
        self.assertEqual(parallel["next"], "api|db")
        self.assertFalse(next_step.immediate_prompt_ready(parallel))
        self.write("03a-design-review-log.md", "**Result:** clean\n")
        self.write("03a-api-contract-review.md", "**Result:** clean\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "design-review-bundled")
        self.write("03a-db-design-review.md", "**Result:** clean\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-b")
        self.write("00-run.md", self.base_card(Mode="full", **{**fields, "Review profile": "full"}))
        self.write("03a-db-design-review.md", "**Result:** pending\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "db-design-review")

    def test_lite_review_bundle_requires_no_lenses_or_stale_evidence(self):
        passed = {"Last stage": "build", "Last Verify": "verify-pass", "Last verify settle-gen": "0",
                  "Last verify-pass at": "2026-12-15T18:00:00+07:00"}
        self.write("00-run.md", self.base_card(**passed))
        route = next_step.evaluate(self.run_dir)
        self.assertEqual(route["bundle"], ["code-review-phase", "test-lite"])
        self.assertIn("Bundle:", next_step.load_prompt_block(self.run_dir, route["next"], bundle=route["bundle"]))
        for additional in ({"Lens plan": "perf"}, {"Stale flags": "test-stale"},
                           {"Has UI / API / DB / auth/PII/schema": "no | no | no | yes", "Lens plan": "security"}):
            self.write("00-run.md", self.base_card(**passed, **additional))
            self.assertNotIn("bundle", next_step.evaluate(self.run_dir))

    def test_simple_mid_open_grill_goes_to_grill(self):
        self.write(
            "00-run.md",
            self.base_card(
                Notes="ideation-confirmed",
                Provenance='ideation-confirmed — user: "Yes build the tax helper"',
            ),
        )
        self.write("02b-grill.md", "# Grill log\n\n**Result:** needs-round\n")
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "grill")

    def test_illegal_skip_review_with_ui_yes(self):
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Review profile": "skip-review",
                    "Has UI / API / DB / auth/PII/schema": "yes | no | no | no",
                }
            ),
        )
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "Stop — illegal skip-review")

    def test_tdd_review_only_when_planned_tests_present(self):
        self.write(
            "00-run.md",
            self.base_card(
                Notes="ideation-confirmed, grill-skip",
                Provenance='ideation-confirmed — user: "Yes build it"; grill-skip — user: "Skip grill"',
            ),
        )
        self.write("03-design.md", "# Design\n\n**Result:** done\n")
        self.write("03a-design-review-log.md", "# Design review\n\n**Result:** clean\n")
        self.write("04-tasks.md", "# Tasks\n\n## Planned tests\n\n| Case | Failing test name |\n|------|---|\n| TC1 | test_tax |\n")
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "tdd-review")
        self.write("04a-tdd-test-review.md", "**Result:** needs more tests\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "fix-tdd-plan")
        self.write("04a-tdd-test-review.md", "**Result:** pending\n")

        # A manual cross-slice check does not count as a planned automated test.
        self.write(
            "04-tasks.md",
            "# Tasks\n\n## Planned tests\n\nN/A\n\n## Cross-slice checks\n\n"
            "| Check ID | Slices | Procedure | Expected |\n"
            "|----------|--------|-----------|----------|\n"
            "| CS1 | S1, S2 | Open the filtered list | Empty state is visible |\n",
        )
        res2 = next_step.evaluate(self.run_dir)
        self.assertEqual(res2["next"], "gate-b")

    def test_post_build_e1_order_finalize_then_smoke_then_adv(self):
        self.write(
            "00-run.md",
            self.base_card(
                Mode="full",
                **{
                    "Review profile": "full",
                    "Has UI / API / DB / auth/PII/schema": "no | yes | no | no",
                    "Last stage": "build",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T18:00:00+07:00",
                    "Last verify settle-gen": "0",
                },
            ),
        )
        self.write("06-test-log.md", "# Test log\n\n**Result:** pending\n**Smoke source:** Build-verify\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "finalize-lens-plan")

        self.write(
            "00-run.md",
            self.base_card(
                Mode="full",
                **{
                    "Review profile": "full",
                    "Has UI / API / DB / auth/PII/schema": "no | yes | no | no",
                    "Last stage": "finalize-lens-plan",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T18:00:00+07:00",
                    "Last verify settle-gen": "0",
                    "Lens plan": "api",
                },
            ),
        )
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "smoke")

        self.write("06-test-log.md", "# Test log\n\n**Result:** pending\n**Smoke source:** Smoke-Task\n**Smoke updated:** 2026-12-16T08:00:00+07:00\n**Smoke revision:** tree:abc123\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "adversarial")

    def test_backloop_requires_gate_b_settled_after_backloop(self):
        self.write("03-design.md", "# Design\n\n**Result:** done\n**Confidence:** high\n")
        self.write("03a-design-review-log.md", "# Design review\n\n**Result:** clean\n")
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Gate B settle gen": "1",
                    "Gate B approved revision": self.gate_b_revision(),
                    "Gate B settled after backloop": "no",
                    "Stale flags": "design-backloop",
                    "Notes": "ideation-confirmed, grill-skip, gate-b auto — gen:1",
                    "Provenance": 'ideation-confirmed — user: "Yes build it"; grill-skip — user: "Skip grill"',
                }
            )
            + "- **06:05** · design-update — settle-gen:1\n",
        )
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-b")

    def test_gate_b_requires_exact_generation_on_each_settle_path(self):
        for field, value in (
            ("gate b approved", "yes — gen:10"),
            ("build armed", "yes — gen:10"),
            ("notes", "gate-b auto — gen:10"),
        ):
            with self.subTest(field=field):
                fields = {field: value, "provenance": "gate-b-approved"}
                log = ["- **06:00** · has-flip (ui) · gen:1", "- **06:05** · gate-b auto — gen:10"]
                self.assertFalse(next_step.is_gate_b_settled(fields, log, 1))
                self.assertTrue(next_step.is_gate_b_settled(fields, [], 10))
        self.assertTrue(next_step.is_gate_b_settled({}, ["- **06:05** · gate-b auto — gen:10"], 10))

    def test_skip_review_happy_path_and_missing_escape(self):
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Review profile": "skip-review",
                    "Last stage": "smoke",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T18:00:00+07:00",
                    "Last verify settle-gen": "0",
                }
            ),
        )
        self.write("06-test-log.md", "# Test log\n\n**Result:** success\n**Smoke source:** Smoke-Task\n**Smoke updated:** 2026-12-16T08:00:00+07:00\n**Smoke revision:** tree:abc123\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "Decision N")

        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Review profile": "skip-review",
                    "Last stage": "smoke",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T18:00:00+07:00",
                    "Last verify settle-gen": "0",
                    "Notes": "smoke-pass",
                    "Provenance": "smoke-pass-rerun — evidence: Smoke-Task + 06 Smoke after verify-pass settle-gen=0",
                }
            ),
        )
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-c")

    def test_partial_gate_c_stays_paused_wait(self):
        self.write(
            "00-run.md",
            self.base_card(
                Status="paused",
                **{
                    "Gate C approved": "commit, push, pr",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T18:00:00+07:00",
                    "Last verify settle-gen": "0",
                },
            ),
        )
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "Stop — stay paused")

    def test_review_stale_and_test_stale_resets(self):
        self.write(
            "00-run.md",
            self.base_card(
                Mode="full",
                **{
                    "Review profile": "full",
                    "Last stage": "build",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T18:05:00+07:00",
                    "Last verify settle-gen": "0",
                    "Stale flags": "review-stale, test-stale",
                },
            ),
        )
        self.write("05-review-log.md", "# Review\n\n## Adversarial\n**Result:** pending\n\n## Quality\n**Result:** pending\n")
        self.write("06-test-log.md", "# Test\n\n**Result:** pending\n**Smoke source:** pending\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "smoke")

    def test_clear_prompt_at_step_0_skips_ideation_roundtrip(self):
        self.write(
            "00-run.md",
            self.base_card(
                Notes="ideation-confirmed",
                Provenance='ideation-confirmed — user: "round tax half-up at 2 decimals"',
            ),
        )
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "design-phase")

    def test_tiny_contract_tweak_keeps_simple_gate_b_auto(self):
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Has UI / API / DB / auth/PII/schema": "no | yes | no | no",
                    "Notes": "ideation-confirmed, grill-skip, tiny-contract-tweak — 1 optional field",
                    "Provenance": 'ideation-confirmed — user: "Add optional note"; grill-skip — user: "Skip"; tiny-contract-tweak — evidence: 1 field in 1 package',
                }
            ),
        )
        self.write("03-design.md", "# Design\n\n**Result:** done\n**Confidence:** high\n")
        self.write("03a-design-review-log.md", "# Design review\n\n**Result:** clean\n")
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "gate-b")
        self.assertEqual(res["gate_b_tier"], "auto")

    def test_verify_fail_retries_and_caps_at_three_for_build_and_fix_stages(self):
        self.write("03-design.md", "# Design\n\n**Result:** done\n**Confidence:** high\n")
        self.write("03a-design-review-log.md", "# Design review\n\n**Result:** clean\n")
        self.write(
            "00-run.md",
            self.base_card(
                Notes="ideation-confirmed, grill-skip, gate-b auto — gen:0",
                Provenance='ideation-confirmed — user: "Fix helper"; grill-skip — user: "Skip grill"',
                **{
                    "Last stage": "build",
                    "Gate B approved revision": self.gate_b_revision(),
                    "Last Verify": "verify-fail",
                    "Verify attempts": "1",
                },
            ),
        )
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "build")

        self.write(
            "00-run.md",
            self.base_card(
                Notes="ideation-confirmed, grill-skip, gate-b auto — gen:0",
                Provenance='ideation-confirmed — user: "Fix helper"; grill-skip — user: "Skip grill"',
                **{
                    "Last stage": "build",
                    "Gate B approved revision": self.gate_b_revision(),
                    "Last Verify": "verify-fail",
                    "Verify attempts": "3",
                },
            ),
        )
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "Decision N")

        # fix-review verify-fail stays in post-build and retries fix-review until cap
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Last stage": "fix-review",
                    "Last Verify": "verify-fail",
                    "Last verify settle-gen": "0",
                    "Verify attempts": "2",
                }
            ),
        )
        res_fix = next_step.evaluate(self.run_dir)
        self.assertEqual(res_fix["phase"], "post-build")
        self.assertEqual(res_fix["next"], "fix-review")

        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Last stage": "fix-tests",
                    "Last Verify": "verify-fail",
                    "Last verify settle-gen": "0",
                    "Verify attempts": "3",
                }
            ),
        )
        res_cap = next_step.evaluate(self.run_dir)
        self.assertEqual(res_cap["phase"], "post-build")
        self.assertEqual(res_cap["next"], "Decision N")

    def test_e1_after_fix_review_runs_smoke_before_adversarial(self):
        self.write(
            "00-run.md",
            self.base_card(
                Mode="full",
                **{
                    "Review profile": "full",
                    "Last stage": "fix-review",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T19:00:00+07:00",
                    "Last verify settle-gen": "0",
                    "Stale flags": "review-stale, test-stale",
                },
            ),
        )
        self.write("05-review-log.md", "# Review\n\n## Adversarial\n**Result:** pending\n\n## Quality\n**Result:** pending\n")
        self.write("06-test-log.md", "# Test\n\n**Result:** pending\n**Smoke source:** pending\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "smoke")

    def test_review_stale_advances_from_adversarial_to_quality(self):
        self.write(
            "00-run.md",
            self.base_card(
                Mode="full",
                **{
                    "Review profile": "full",
                    "Last stage": "adversarial",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T19:05:00+07:00",
                    "Last verify settle-gen": "0",
                    "Stale flags": "review-stale",
                },
            ),
        )
        self.write("06-test-log.md", "# Test\n\n**Result:** pending\n**Smoke source:** Smoke-Task\n**Smoke updated:** 2026-12-16T08:00:00+07:00\n**Smoke revision:** tree:abc123\n")
        self.write("05-review-log.md", "# Review\n\n## Adversarial\n**Result:** clean\n**Reviewed revision:** tree:abc123\n\n## Quality\n**Result:** pending\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "quality")

    def test_parallel_lenses_and_merge_findings(self):
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Has UI / API / DB / auth/PII/schema": "no | yes | yes | no",
                    "Lens plan": "api, db",
                    "Last stage": "code-review-phase",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T19:05:00+07:00",
                    "Last verify settle-gen": "0",
                }
            ),
        )
        self.write("05-review-log.md", "# Review\n\n## Adversarial\n**Result:** clean\n**Reviewed revision:** tree:abc123\n\n## Quality\n**Result:** clean\n**Reviewed revision:** tree:abc123\n\n## Merged\n**Result:** pending\n")
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "lens-api|lens-db")
        self.assertEqual(res["skill"], "my-dev-flow-v4-review")

        self.write("05-lens-api.md", "# Lens\n\n**Lens:** api\n**Result:** clean\n**Reviewed revision:** tree:abc123\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "lens-db")

        self.write("05-lens-db.md", "# Lens\n\n**Lens:** db\n**Result:** clean\n**Reviewed revision:** tree:abc123\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "merge-findings")

    def test_skip_review_user_waiver_and_boundary_parsing(self):
        # User-quoted docs-only waiver satisfies skip-review without forcing smoke
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Review profile": "skip-review",
                    "Last stage": "build",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T19:10:00+07:00",
                    "Last verify settle-gen": "0",
                    "Notes": "docs-only",
                    "Provenance": 'docs-only — user: "Typo fix in README only"',
                }
            ),
        )
        self.write("06-test-log.md", "# Test\n\n**Result:** pending\n**Smoke source:** Build-verify\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-c")

        # Substring collision in Notes must not count as smoke-pass
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Review profile": "skip-review",
                    "Last stage": "smoke",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T19:10:00+07:00",
                    "Last verify settle-gen": "0",
                    "Notes": "smoke-pass-blocked",
                    "Provenance": "smoke-pass-rerun — evidence: Smoke-Task",
                }
            ),
        )
        self.write("06-test-log.md", "# Test\n\n**Result:** success\n**Smoke source:** Smoke-Task\n**Smoke updated:** 2026-12-16T08:00:00+07:00\n**Smoke revision:** tree:abc123\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "Decision N")

        # Gate B approved: no must not settle Gate B even with prior provenance
        self.write(
            "00-run.md",
            self.base_card(
                Mode="full",
                **{
                    "Review profile": "full",
                    "Gate B approved": "no",
                    "Notes": "ideation-confirmed, grill-skip",
                    "Provenance": 'ideation-confirmed — user: "Build full flow"; grill-skip — user: "Skip grill"; gate-b-approved — user: "Yes build at gen 0"',
                },
            ),
        )
        self.write("01a-gate-a.md", "# Gate A\n\n**Result:** ok\n")
        self.write("02-skim.md", "# Skim\n\n**Result:** done\n")
        self.write("02-analysis.md", "# Analysis\n\n**Result:** done\n")
        self.write("02b-grill.md", "# Grill\n\n**Result:** frontier-empty\n")
        self.write("03-design.md", "# Design\n\n**Result:** done\n")
        self.write("03a-design-review-log.md", "# Design review\n\n**Result:** clean\n")
        self.write("03a-api-contract-review.md", "# API\n\n**Result:** clean\n")
        self.write("03a-db-design-review.md", "# DB\n\n**Result:** clean\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-b")

    def test_mid_run_upgrade_design_stale_routes_to_design(self):
        self.write(
            "00-run.md",
            self.base_card(
                Mode="full",
                **{
                    "Review profile": "full",
                    "Gate B settle gen": "1",
                    "Stale flags": "design-stale",
                    "Notes": "ideation-confirmed, grill-skip",
                    "Provenance": 'ideation-confirmed — user: "Upgrade to full"; grill-skip — user: "Skip grill"',
                },
            ),
        )
        self.write("01a-gate-a.md", "# Gate A\n\n**Result:** ok\n")
        self.write("02-skim.md", "# Skim\n\n**Result:** done\n")
        self.write("02-analysis.md", "# Analysis\n\n**Result:** done\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "design")

    def test_pending_parallel_blocks_advancing(self):
        self.write(
            "00-run.md",
            self.base_card(
                Mode="full",
                **{
                    "Review profile": "full",
                    "Has UI / API / DB / auth/PII/schema": "no | yes | yes | no",
                    "Pending parallel": "db-design-review",
                    "Notes": "ideation-confirmed, grill-skip",
                    "Provenance": 'ideation-confirmed — user: "Full API+DB"; grill-skip — user: "Skip"',
                },
            ),
        )
        self.write("01a-gate-a.md", "# Gate A\n\n**Result:** ok\n")
        self.write("02-skim.md", "# Skim\n\n**Result:** done\n")
        self.write("02-analysis.md", "# Analysis\n\n**Result:** done\n")
        self.write("03-design.md", "# Design\n\n**Result:** done\n")
        self.write("03a-api-contract-review.md", "# API\n\n**Result:** clean\n")
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "Wait — pending parallel")
        self.assertEqual(res["pending_parallel"], ["db-design-review"])

    def test_paused_with_build_armed_no_is_not_paused_wait(self):
        self.write(
            "00-run.md",
            self.base_card(
                Status="paused",
                **{
                    "Build armed": "no",
                    "Notes": "ideation-confirmed",
                    "Provenance": 'ideation-confirmed — user: "Fix helper"',
                },
            ),
        )
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "design-phase")

    def test_review_stale_unreset_stops_instead_of_looping(self):
        self.write(
            "00-run.md",
            self.base_card(
                Mode="full",
                **{
                    "Review profile": "full",
                    "Last stage": "quality",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T19:05:00+07:00",
                    "Last verify settle-gen": "0",
                    "Stale flags": "review-stale",
                },
            ),
        )
        self.write("06-test-log.md", "# Test\n\n**Result:** pending\n**Smoke source:** Smoke-Task\n**Smoke updated:** 2026-12-16T08:00:00+07:00\n**Smoke revision:** tree:abc123\n")
        self.write("05-review-log.md", "# Review\n\n## Adversarial\n**Result:** clean\n**Reviewed revision:** tree:abc123\n\n## Quality\n**Result:** clean\n**Reviewed revision:** tree:abc123\n")
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "Decision N")
        self.assertTrue(any("review-stale" in e for e in res["validation_errors"]))

    def test_merge_aborted_log_does_not_mark_done_while_success_does(self):
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Last stage": "merge",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T19:10:00+07:00",
                    "Last verify settle-gen": "0",
                    "Test path last run": "lite",
                    "Gate C approved": "commit, push, pr, merge",
                    "Provenance": 'gate-c-approved — user: "Yes commit push PR and merge"',
                }
            )
            + "- **19:15** · merge · aborted — prior test success stale\n",
        )
        self.write("05-review-log.md", "# Review\n\n## Adversarial\n**Result:** clean\n**Reviewed revision:** tree:abc123\n\n## Quality\n**Result:** clean\n**Reviewed revision:** tree:abc123\n")
        self.write("06-test-log.md", "# Test\n\n**Result:** success\n**Test path last run:** lite\n**Updated:** 2026-12-16T08:00:00+07:00\n**Verified revision:** tree:abc123\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-c")

        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Last stage": "merge",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T19:10:00+07:00",
                    "Last verify settle-gen": "0",
                    "Test path last run": "lite",
                    "Gate C approved": "commit, push, pr, merge",
                    "Provenance": 'gate-c-approved — user: "Yes commit push PR and merge"',
                }
            )
            + "- **19:20** · merge · success\n",
        )
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "Stop")

    def test_merge_prose_does_not_override_ledger_or_loose_substring(self):
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Last stage": "merge",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T19:10:00+07:00",
                    "Last verify settle-gen": "0",
                    "Test path last run": "lite",
                    "Gate C approved": "merge",
                    "Gate C revision": "tree:abc123",
                    "Gate C execution": '{"merge":{"target":"origin PR #1","state":"pending"}}',
                    "Provenance": 'gate-c-approved — user: "Yes merge PR #1 now"',
                }
            )
            + "- **19:20** · merge · success\n",
        )
        self.write("05-review-log.md", "# Review\n\n## Adversarial\n**Result:** clean\n**Reviewed revision:** tree:abc123\n\n## Quality\n**Result:** clean\n**Reviewed revision:** tree:abc123\n")
        self.write("06-test-log.md", "# Test\n\n**Result:** success\n**Test path last run:** lite\n**Updated:** 2026-12-16T08:00:00+07:00\n**Verified revision:** tree:abc123\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "merge")

        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Last stage": "merge",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-15T19:10:00+07:00",
                    "Last verify settle-gen": "0",
                    "Test path last run": "lite",
                    "Gate C approved": "commit",
                    "Provenance": 'gate-c-approved — user: "Yes commit changes"',
                }
            )
            + "- **19:20** · merge · started after test success\n",
        )
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-c")

    def test_routing_md_stage_map_matches_skill_map(self):
        import re

        routing_path = pathlib.Path(__file__).resolve().parent.parent / "references" / "routing.md"
        text = routing_path.read_text(encoding="utf-8")
        section = text.split("## Stage map", 1)[1]
        doc_stages: set[str] = set()
        for line in section.splitlines():
            if not line.startswith("|") or line.startswith("|---") or "Next |" in line:
                continue
            cell = re.split(r"(?<!\\)\|", line)[1].strip()
            cell = re.sub(r"\*\(.*?\)\*", "", cell)
            for match in re.findall(r"`([^`]+)`", cell):
                stage = match.replace(r"\|", "|")
                if stage.startswith("lens-"):
                    continue
                doc_stages.add(stage)
        self.assertEqual(doc_stages, set(next_step.SKILL_MAP.keys()))

    def test_prompt_inputs_cover_all_subflow_stages(self):
        import _card_lib

        missing = set(_card_lib.SUBFLOW_STAGE_SKILL.keys()) - set(_card_lib.PROMPT_INPUTS.keys())
        self.assertEqual(missing, set())

    def test_notes_prose_does_not_trigger_stale_or_paused_wait(self):
        fields, _ = next_step.parse_card(
            self.base_card(
                Status="paused",
                Notes="tiny-contract-tweak — fixed test-stale waiting check",
                **{"Stale flags": "none"},
            )
        )
        self.assertEqual(next_step.active_stale_flags(fields), set())
        self.assertFalse(next_step.is_paused_wait(fields))

        # Legacy card with no Stale flags line still honors exact stale token in Notes.
        legacy_text = "\n".join(
            l for l in self.base_card(Notes="test-stale").splitlines() if not l.startswith("- **Stale flags:**")
        )
        legacy_fields, _ = next_step.parse_card(legacy_text)
        self.assertEqual(next_step.active_stale_flags(legacy_fields), {"test-stale"})

        # Explicit waiting token at start of entry still triggers paused-wait.
        wait_fields, _ = next_step.parse_card(self.base_card(Status="paused", Notes="waiting — user veto window"))
        self.assertTrue(next_step.is_paused_wait(wait_fields))

    def test_has_planned_tests_ignores_bold_na_bullet(self):
        self.write("04-tasks.md", "# Tasks\n\n## Planned tests\n\n- **N/A:** pure wiring\n")
        self.assertFalse(next_step.has_planned_tests(self.run_dir / "04-tasks.md"))

    def test_validate_invariants_rejects_negative_integers(self):
        self.write("00-run.md", self.base_card(**{"Gate B settle gen": "-1", "Verify attempts": "-2"}))
        res = next_step.evaluate(self.run_dir)
        self.assertTrue(any("Gate B settle gen" in e for e in res["validation_errors"]))
        self.assertTrue(any("Verify attempts" in e for e in res["validation_errors"]))

    def test_confidence_and_reuse_existing_auth_gate_tiers(self):
        # auth=yes with reuse-existing-auth provenance and high confidence -> Gate B auto, Gate C blocking.
        self.write(
            "00-run.md",
            self.base_card(
                Confidence="high",
                **{
                    "Has UI / API / DB / auth/PII/schema": "no | yes | no | yes",
                    "Notes": "ideation-confirmed, grill-skip, reuse-existing-auth",
                    "Provenance": (
                        'ideation-confirmed — user: "Add protected endpoint"; '
                        'grill-skip — user: "Reuse existing guard"; '
                        "reuse-existing-auth — evidence: src/auth/guard.ts"
                    ),
                },
            ),
        )
        self.write("03-design.md", "# Design\n\n**Result:** done\n")
        self.write("03a-design-review-log.md", "# Review\n\n**Result:** clean\n")
        self.write("03a-api-contract-review.md", "# API\n\n**Result:** clean\n")
        self.write("04-tasks.md", "# Tasks\n\n## Planned tests\n\nN/A\n")
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "gate-b")
        self.assertEqual(res["gate_b_tier"], "auto")

        # Confidence: low forces Gate B blocking even with auth=no.
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Has UI / API / DB / auth/PII/schema": "no | no | no | no",
                    "Notes": "ideation-confirmed, grill-skip",
                    "Provenance": 'ideation-confirmed — user: "Change helper"; grill-skip — user: "Skip grill"',
                },
            ),
        )
        self.write("03-design.md", "**Result:** done\n**Confidence:** Low — unresolved behavior\n")
        res_low = next_step.evaluate(self.run_dir)
        self.assertEqual(res_low["next"], "gate-b")
        self.assertEqual(res_low["gate_b_tier"], "blocking")

        # Low confidence or merge-only auto provenance keeps Gate C blocking.
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Last stage": "test-lite",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-19T10:00:00+07:00",
                    "Last verify settle-gen": "0",
                    "Test path last run": "lite",
                },
            ),
        )
        self.write("05-review-log.md", "## Adversarial\n**Result:** clean\n**Reviewed revision:** tree:abc123\n## Quality\n**Result:** clean\n**Reviewed revision:** tree:abc123\n")
        self.write("06-test-log.md", "**Result:** success\n**Test path last run:** lite\n**Updated:** 2026-12-19T10:05:00+07:00\n**Verified revision:** tree:abc123\n")
        gc_low = next_step.evaluate(self.run_dir)
        self.assertEqual(gc_low["next"], "gate-c")
        self.assertEqual(gc_low["gate_c_tier"], "blocking")

        card = self.run_dir / "00-run.md"
        original = card.read_text(encoding="utf-8")
        auto_approved = (
            '- **Gate C tier:** auto\n'
            '- **Gate C revision:** tree:abc123\n'
            '- **Gate C execution:** {"push":{"target":"origin feature","state":"pending"}}\n'
        )
        self.write("00-run.md", original.replace(
            "- **Gate C approved:** none\n", "- **Gate C approved:** push\n" + auto_approved,
        ).replace("- **Provenance:** none", "- **Provenance:** gate-c-auto — evidence: prior clean checks"))
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-c")
        self.write("03-design.md", "**Result:** done\n**Confidence:** high — known contract\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["gate_c_tier"], "blocking")
        self.write("00-run.md", card.read_text(encoding="utf-8").replace(
            "- **Gate C tier:** auto\n",
            '- **Gate C tier:** auto\n- **Delivery intent:** {"quote":"Push this branch","targets":{"push":{}}}\n',
        ))
        self.assertEqual(next_step.evaluate(self.run_dir)["gate_c_action"], "push")

    def test_invalid_unedited_mode_and_backtick_result_and_canonical_04a(self):
        self.write("00-run.md", self.base_card(Mode="simple | full"))
        res_bad = next_step.evaluate(self.run_dir)
        self.assertEqual(res_bad["next"], "Stop — invalid card fields")
        self.assertTrue(res_bad["validation_errors"])

        self.write(
            "00-run.md",
            self.base_card(
                Notes="ideation-confirmed, grill-skip, 04a-skipped",
                Provenance='ideation-confirmed — user: "Fix helper"; grill-skip — user: "Skip"; 04a-skipped — user: "Skip 04a review"',
            ),
        )
        self.write("03-design.md", "# Design\n\n**Result:** `done`\n")
        self.write("03a-design-review-log.md", "# Design review\n\n**Result:** `clean` <!-- ok -->\n")
        self.write("04-tasks.md", "# Tasks\n\n## Planned tests\n\n| Case | Failing test name |\n|------|---|\n| TC1 | test_tax |\n")
        res_ok = next_step.evaluate(self.run_dir)
        self.assertEqual(res_ok["next"], "gate-b")
        self.assertEqual(res_ok["validation_errors"], [])

    def test_format_compact_omits_empty_optional_fields(self):
        self.write("00-run.md", self.base_card())
        res = next_step.evaluate(self.run_dir)
        line = next_step.format_compact(res)
        self.assertIn("next=ideation", line)
        self.assertIn("skill=my-dev-flow-v4-design", line)
        self.assertNotIn("blocked=", line)
        self.assertNotIn("err=", line)

    def test_risk_gated_gate_b_and_auto_security_lens(self):
        # Low-risk Mode full (auth=no, known api/db, no backloop) auto-settles Gate B
        self.write(
            "00-run.md",
            self.base_card(
                Mode="full",
                **{
                    "Review profile": "full",
                    "Has UI / API / DB / auth/PII/schema": "no | yes | yes | no",
                    "Notes": "ideation-confirmed, grill-skip",
                    "Provenance": 'ideation-confirmed — user: "Add endpoint and table"; grill-skip — user: "Skip"',
                },
            ),
        )
        self.write("01a-gate-a.md", "# Gate A\n\n**Result:** ok\n")
        self.write("02-skim.md", "# Skim\n\n**Result:** done\n")
        self.write("02-analysis.md", "# Analysis\n\n**Result:** done\n")
        self.write("03-design.md", "# Design\n\n**Result:** done\n**Confidence:** high\n")
        self.write("03a-api-contract-review.md", "# API\n\n**Result:** clean\n")
        self.write("03a-db-design-review.md", "# DB\n\n**Result:** clean\n")
        self.write("03a-design-review-log.md", "# Design review\n\n**Result:** clean\n")
        res_gb = next_step.evaluate(self.run_dir)
        self.assertEqual(res_gb["next"], "gate-b")
        self.assertEqual(res_gb["gate_b_tier"], "auto")
        self.assertIn("tier=auto", next_step.format_compact(res_gb))

        card = (self.run_dir / "00-run.md").read_text(encoding="utf-8")
        self.write(
            "00-run.md",
            card.replace(
                "**Notes:** ideation-confirmed, grill-skip",
                "**Notes:** ideation-confirmed, grill-skip, destructive-migration",
            ),
        )
        res_destructive = next_step.evaluate(self.run_dir)
        self.assertEqual(res_destructive["next"], "gate-b")
        self.assertEqual(res_destructive["gate_b_tier"], "blocking")

        # auth=yes keeps Gate B blocking and auto-requires security lens post-build
        self.write(
            "00-run.md",
            self.base_card(
                Mode="simple",
                **{
                    "Has UI / API / DB / auth/PII/schema": "no | no | no | yes",
                    "Notes": "ideation-confirmed, grill-skip",
                    "Provenance": 'ideation-confirmed — user: "Add auth guard"; grill-skip — user: "Skip"',
                },
            ),
        )
        self.assertEqual(next_step.evaluate(self.run_dir)["gate_b_tier"], "blocking")

        self.write(
            "00-run.md",
            self.base_card(
                Mode="simple",
                **{
                    "Has UI / API / DB / auth/PII/schema": "no | no | no | yes",
                    "Last stage": "build",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-16T06:30:00+07:00",
                    "Last verify settle-gen": "0",
                },
            ),
        )
        res_sec = next_step.evaluate(self.run_dir)
        self.assertEqual(res_sec["next"], "finalize-lens-plan")
        self.assertIn("security", res_sec["reason"])

    def test_tdd_review_maps_to_design_review_and_custom_header_skipped(self):
        self.write(
            "00-run.md",
            self.base_card(
                Notes="ideation-confirmed, grill-skip",
                Provenance='ideation-confirmed — user: "Build it"; grill-skip — user: "Skip"',
            ),
        )
        self.write("03-design.md", "# Design\n\n**Result:** done\n")
        self.write("03a-design-review-log.md", "# Design review\n\n**Result:** clean\n")
        self.write("04-tasks.md", "# Tasks\n\n## Planned tests\n\n| ID | Test name |\n|---|---|\n| | |\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-b")

        self.write("04-tasks.md", "# Tasks\n\n## Planned tests\n\n| ID | Test name |\n|---|---|\n| T1 | test_add |\n")
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "tdd-review")
        self.assertEqual(res["skill"], "my-dev-flow-v4-design-review")

    def test_fix_review_with_merged_needs_fix_routes_to_merge_findings(self):
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Has UI / API / DB / auth/PII/schema": "no | yes | yes | no",
                    "Lens plan": "api, db",
                    "Last stage": "fix-review",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-16T06:30:00+07:00",
                    "Last verify settle-gen": "0",
                }
            ),
        )
        self.write("05-review-log.md", "# Review\n\n## Adversarial\n**Result:** clean\n**Reviewed revision:** tree:abc123\n\n## Quality\n**Result:** clean\n**Reviewed revision:** tree:abc123\n\n## Merged\n**Result:** needs fix\n**Reviewed revision:** tree:abc123\n")
        self.write("05-lens-api.md", "# Lens\n\n**Lens:** api\n**Result:** clean\n**Reviewed revision:** tree:abc123\n")
        self.write("05-lens-db.md", "# Lens\n\n**Lens:** db\n**Result:** clean\n**Reviewed revision:** tree:abc123\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "merge-findings")

    def test_stale_updated_timestamp_on_test_log_blocks_success(self):
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Last stage": "build",
                    "Last Verify": "verify-pass",
                    "Last verify-pass at": "2026-12-16T07:00:00+07:00",
                    "Last verify settle-gen": "0",
                }
            ),
        )
        self.write("05-review-log.md", "# Review\n\n## Adversarial\n**Result:** clean\n**Reviewed revision:** tree:abc123\n\n## Quality\n**Result:** clean\n**Reviewed revision:** tree:abc123\n")
        self.write(
            "06-test-log.md",
            "# Test\n\n**Result:** success\n**Test path last run:** lite\n**Updated:** 2026-12-16T06:50:00+07:00\n",
        )
        res = next_step.evaluate(self.run_dir)
        self.assertEqual(res["next"], "test-lite")
        self.assertTrue(any("Updated is older than Last verify-pass at" in e for e in res["validation_errors"]))
        command = [sys.executable, "-B", str(SCRIPT_PATH), str(self.run_dir), "--validate", "--compact", "--prompt"]
        output = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(output.returncode, 1)
        self.assertNotIn("Open:", output.stdout)

        passed = "**Result:** success\n**Test path last run:** lite\n"
        for body in (
            "**Verified revision:** tree:abc123\n",
            "**Updated:** 2026-12-16T08:00:00+07:00\n",
            "**Updated:** 2026-12-16T08:00:00+07:00\n**Verified revision:** tree:wrong\n",
        ):
            with self.subTest(body=body):
                self.write("06-test-log.md", passed + body)
                self.assertEqual(next_step.evaluate(self.run_dir)["next"], "test-lite")

    def test_load_prompt_block_emits_compact_handoff(self):
        self.write("00-run.md", self.base_card())
        block = next_step.load_prompt_block(self.run_dir, "ideation")
        self.assertIsNotNone(block)
        self.assertIn("Skill: my-dev-flow-v4-design", block or "")
        self.assertIn("Rules:", block or "")


if __name__ == "__main__":
    unittest.main()
