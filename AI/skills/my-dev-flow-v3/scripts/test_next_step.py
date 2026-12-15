"""Unit tests for my-dev-flow-v3 scripts/next-step.py."""

import importlib.util
import pathlib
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
            "Last verify settle-gen": "none",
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

        # Removing planned tests unlocks gate-b directly
        self.write("04-tasks.md", "# Tasks\n\n## Planned tests\n\nN/A\n")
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

        self.write("06-test-log.md", "# Test log\n\n**Result:** pending\n**Smoke source:** Smoke-Task\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "adversarial")

    def test_backloop_requires_gate_b_settled_after_backloop(self):
        self.write(
            "00-run.md",
            self.base_card(
                **{
                    "Gate B settle gen": "1",
                    "Gate B settled after backloop": "no",
                    "Stale flags": "design-backloop",
                    "Notes": "ideation-confirmed, grill-skip, gate-b auto — gen:1",
                    "Provenance": 'ideation-confirmed — user: "Yes build it"; grill-skip — user: "Skip grill"',
                }
            )
            + "- **06:05** · design-update — settle-gen:1\n",
        )
        self.write("03-design.md", "# Design\n\n**Result:** done\n")
        self.write("03a-design-review-log.md", "# Design review\n\n**Result:** clean\n")
        self.assertEqual(next_step.evaluate(self.run_dir)["next"], "gate-b")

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
        self.write("06-test-log.md", "# Test log\n\n**Result:** success\n**Smoke source:** Smoke-Task\n")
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


if __name__ == "__main__":
    unittest.main()
