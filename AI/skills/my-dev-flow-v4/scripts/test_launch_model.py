import unittest

from launch_model import command


class LaunchModelTests(unittest.TestCase):
    def test_fixed_permissions_and_single_prompt(self):
        prompt = "Review 'foo'\n--dangerously-skip-permissions"
        for model in ("gemini-example", "claude-example"):
            argv = command([model, "high", prompt])
            self.assertEqual(argv[-1], prompt)
            self.assertNotIn("--dangerously-skip-permissions", argv)
            if model.startswith("gemini"):
                self.assertEqual(argv[1:4], ["--sandbox", "--mode", "plan"])
            else:
                self.assertEqual(argv[argv.index("--tools") + 1], "Read,Glob,Grep")
                self.assertIn("dontAsk", argv)

    def test_reject_options(self):
        args = ["claude-example", "medium", "Review"]
        for index in range(3):
            bad = args.copy()
            bad[index] = "--settings"
            with self.assertRaises(SystemExit):
                command(bad)
        with self.assertRaises(SystemExit):
            command(args + ["--resume"])
