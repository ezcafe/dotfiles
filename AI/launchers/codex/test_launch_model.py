import unittest

from launch_model import command


class LaunchModelTests(unittest.TestCase):
    def test_fixed_permissions_and_single_prompt(self):
        prompt = "Review 'foo'\n--dangerously-skip-permissions"
        for model in ("gemini-helium-medium", "claude-haiku-5-5"):
            argv = command([model, "medium", prompt])
            self.assertEqual(argv[-1], prompt)
            self.assertNotIn("--dangerously-skip-permissions", argv)
            if model.startswith("gemini"):
                self.assertEqual(argv[1:4], ["--sandbox", "--mode", "plan"])
            else:
                self.assertEqual(argv[argv.index("--tools") + 1], "Read,Glob,Grep")
                self.assertIn("dontAsk", argv)

    def test_reject_other_models_and_efforts(self):
        for model in ("gemini-helium-medium", "claude-haiku-5-5"):
            for effort in ("low", "high", "xhigh", "max", "auto"):
                with self.subTest(model=model, effort=effort), self.assertRaises(SystemExit):
                    command([model, effort, "Review"])
        for model in ("gemini-4-hydrogen-high", "gemini-helium-high", "claude-sonnet", "claude-haiku-5-5-extra"):
            with self.subTest(model=model), self.assertRaises(SystemExit):
                command([model, "medium", "Review"])

    def test_reject_options(self):
        args = ["claude-haiku-5-5", "medium", "Review"]
        for index in range(3):
            bad = args.copy()
            bad[index] = "--settings"
            with self.assertRaises(SystemExit):
                command(bad)
        with self.assertRaises(SystemExit):
            command(args + ["--resume"])
