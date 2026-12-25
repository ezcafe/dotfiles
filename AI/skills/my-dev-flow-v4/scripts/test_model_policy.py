"""Standalone selection and evidence regression tests. No live launcher required."""
import json
import unittest

from _models import inventory_rows, launch_config, preferred_effort, select_plan


class ModelPolicyTests(unittest.TestCase):
    def setUp(self):
        self.rows = inventory_rows([
            dict(runtime="local", model=f"{family}-{tier}", family=family, tier=tier,
                 efforts=["low", "medium", "high"], capabilities=capabilities)
            for family, capabilities in (("gpt", ["design", "code", "merge"]),
                                  ("gemini", ["design-review", "code-review"]))
            for tier in ("economy", "standard", "advanced")
        ])

    def test_stage_choices_and_inventory_order(self):
        fields = {"mode": "full", "review profile": "full", "run endpoint": "delivery"}
        plan = select_plan(self.rows, fields, allow_fallback=False)
        self.assertEqual(plan, select_plan(self.rows[::-1], fields, allow_fallback=False))
        fields["model plan"] = json.dumps(plan)
        for stage, tier, effort in (
            ("gate-a", "economy", "low"), ("skim", "economy", "low"), ("design", "advanced", "high"),
            ("analyze", "standard", "medium"), ("build", "standard", "medium"),
            ("adversarial", "advanced", "high"), ("quality", "standard", "medium"),
            ("smoke", "economy", "low"), ("test-lite", "economy", "low"), ("fix-tests", "economy", "low"),
            ("test-full", "standard", "medium"),
            ("lens-security", "advanced", "high"), ("merge", "economy", "low"),
        ):
            with self.subTest(stage=stage):
                launch = launch_config(stage, fields)
                self.assertTrue(launch["model"].endswith(tier))
                self.assertEqual(launch["effort"], effort)

    def test_scoped_escalation_and_frozen_writer(self):
        fields = {"repair counts": '{"0/test-lite/T1":2}', "mode": "simple"}
        fields["model plan"] = json.dumps(select_plan(self.rows, fields, allow_fallback=False))
        for stage in ("test-lite", "fix-tests"):
            self.assertEqual(launch_config(stage, fields)["effort"], "high")
        for stage in ("fix-review", "quality", "build"):
            self.assertEqual(launch_config(stage, fields)["effort"], "medium")
        fields["gate b settle gen"] = "1"
        self.assertEqual(launch_config("fix-tests", fields)["effort"], "low")
        self.assertTrue(launch_config("fix-tests", fields)["model"].endswith("economy"))
        fields["verify attempts"] = "2"
        self.assertEqual(launch_config("build", fields)["model"], "gpt-advanced")
        fields["writer attempt"] = '{"stage":"build","target":["standard","medium"]}'
        self.assertEqual(launch_config("build", fields)["model"], "gpt-standard")

    def test_sparse_effort_and_independence(self):
        self.assertEqual(preferred_effort(["ultra", "low"], "medium"), "low")
        self.assertEqual(preferred_effort(["adaptive", "max"], "medium"), "adaptive")
        fields = {"author families": "Design: gemini | Code: none"}
        with self.assertRaisesRegex(ValueError, "independent"):
            select_plan(self.rows, fields, allow_fallback=False)
        with self.assertRaisesRegex(ValueError, "tier"):
            inventory_rows([{**self.rows[0], "tier": "invalid"}])

    def test_design_only_inventory_for_planning(self):
        inventory = [{**r, "capabilities": [r["capabilities"][0]]} for r in self.rows]
        plan = select_plan(inventory, {"stop after": "plan"}, allow_fallback=False)
        self.assertEqual(set(plan), {"design", "design-review"})
        with self.assertRaisesRegex(ValueError, "code/code-review"):
            select_plan(inventory, {}, allow_fallback=False)
