"""Exercise the user profile and preparation boundaries for v4 context."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).with_name("context-provider.py").resolve()


class ContextProviderTests(unittest.TestCase):
    def setUp(self):
        self.scratch = TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)
        self.env = dict(
            os.environ, XDG_CONFIG_HOME=str(self.root / "config"),
            XDG_CACHE_HOME=str(self.root / "cache"),
        )

    def provider(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args],
            cwd=cwd or self.root, env=self.env, check=True,
            text=True, capture_output=True,
        )

    def test_choice_persists_across_working_directories(self):
        self.assertEqual(json.loads(self.provider("show").stdout), {"provider": "source", "saved": False})
        self.provider("select", "graphify")
        another_repo = self.root / "another-repo"
        another_repo.mkdir()
        self.assertEqual(
            json.loads(self.provider("show", cwd=another_repo).stdout),
            {"provider": "graphify"},
        )
        self.provider("select", "source")
        self.assertEqual(json.loads(self.provider("show", cwd=another_repo).stdout), {"provider": "source"})

    def test_other_provider_can_be_learned_after_selection(self):
        self.provider("select", "other")
        self.assertEqual(json.loads(self.provider("show").stdout), {"provider": "other"})
        guide = self.root / "temporary-guide.md"
        guide.write_text("Use the workspace ID to look up callers.\n", encoding="utf-8")
        self.provider(
            "select", "other", "--name", "Example Graph", "--source",
            "User-supplied provider manual", "--guide", str(guide),
        )
        guide.unlink()
        saved = json.loads(self.provider("show").stdout)
        self.assertEqual(saved["source"], "User-supplied provider manual")
        self.assertEqual(saved["guide"], "Use the workspace ID to look up callers.")

    @unittest.skipUnless(shutil.which("graphify"), "requires Graphify CLI")
    def test_managed_graph_stays_preferred_after_rollback_and_cleanup(self):
        self.env.update(
            GRAPHIFY_BACKEND="none", GRAPHIFY_VIZ_NODE_LIMIT="0",
            GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.test",
            GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.test",
        )

        def run(*command):
            subprocess.run(command, cwd=self.root, env=self.env, check=True, capture_output=True)

        def prepare(*flags):
            return json.loads(self.provider("prepare-graphify", *flags).stdout)

        def symbols(preparation):
            graph = json.loads(Path(preparation["graph"]).read_text())
            return {node["label"].partition("(")[0] for node in graph["nodes"]}

        source = self.root / "invoice.py"
        stable = "def invoice_total(cents):\n    return cents / 100\n"
        source.write_text(stable, encoding="utf-8")
        run("git", "init", "-q")
        run("git", "add", "invoice.py")
        run("git", "commit", "-qm", "Invoice total")
        legacy = "def old_total(cents):\n    return cents\n"
        source.write_text(stable + legacy, encoding="utf-8")
        run("git", "add", "invoice.py")
        run("git", "commit", "-qm", "Add obsolete helper")
        run("graphify", "extract", ".", "--code-only", "--no-cluster")
        project = prepare()
        self.assertFalse(project["managed"])
        self.assertEqual(project["freshness"], "unconfirmed")
        self.assertIn("old_total", symbols(project))

        run("git", "revert", "--no-edit", "HEAD")
        managed = prepare("--refresh")
        self.assertTrue(managed["managed"])
        self.assertNotIn("old_total", symbols(managed))
        self.assertEqual(prepare()["graph"], managed["graph"])
        self.assertIn("old_total", symbols(project))

        for change, rollback in (
            ("temporary_total", lambda: run("git", "restore", "invoice.py")),
            ("unused_total", lambda: source.write_text(stable, encoding="utf-8")),
        ):
            with self.subTest(change=change):
                source.write_text(stable + f"def {change}(cents):\n    return cents\n", encoding="utf-8")
                self.assertIn(change, symbols(prepare()))
                rollback()
                self.assertNotIn(change, symbols(prepare("--refresh")))


if __name__ == "__main__":
    unittest.main()
