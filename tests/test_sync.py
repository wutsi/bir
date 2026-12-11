"""Tests for tools/sync.py: vendoring the kit into a scratch git repository, then checking the result."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIR = Path(__file__).resolve().parents[1]
SYNC = BIR / "tools/sync.py"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_kit = _load("check_kit", BIR / "kit/scripts/check_kit.py")


class SyncTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        subprocess.run(["git", "init", "-q", str(self.project)], check=True)
        (self.project / "AGENTS.md").write_text("# AGENTS.md\n")
        (self.project / "CLAUDE.md").write_text("@AGENTS.md\n")

    def tearDown(self):
        self._tmp.cleanup()

    def sync(self, *args):
        return subprocess.run(
            [sys.executable, str(SYNC), str(self.project), *args], capture_output=True, text=True
        )

    def test_first_sync_installs_the_kit(self):
        result = self.sync()
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        agents = self.project / ".agents"
        self.assertTrue((agents / "agents/developer.md").exists())
        self.assertTrue((agents / "project-profile.yaml").exists())
        self.assertEqual("../.agents/skills", os.readlink(self.project / ".claude/skills"))
        self.assertTrue((self.project / ".claude/agents/developer.md").exists())
        self.assertTrue((self.project / ".opencode/agents/developer.md").exists())
        lock = json.loads((agents / "kit.lock").read_text())
        self.assertIn("agents/developer.md", lock["files"])
        self.assertNotIn("project-profile.yaml", lock["files"])

    def test_synced_template_project_passes_the_kit_check(self):
        self.assertEqual(0, self.sync().returncode)
        self.assertEqual([], check_kit.main(self.project))

    def test_second_sync_is_in_sync(self):
        self.sync()
        result = self.sync("--check")
        self.assertEqual(0, result.returncode, result.stdout)

    def test_profile_is_never_overwritten(self):
        self.sync()
        profile = self.project / ".agents/project-profile.yaml"
        profile.write_text(profile.read_text().replace("My Project", "Board"))
        self.sync("--force")
        self.assertIn("project: Board", profile.read_text())

    def test_local_edit_is_refused(self):
        self.sync()
        edited = self.project / ".agents/agents/developer.md"
        edited.write_text(edited.read_text() + "\nA local rule.\n")
        result = self.sync()
        self.assertEqual(1, result.returncode)
        self.assertIn(".agents/agents/developer.md", result.stdout)
        self.assertIn("A local rule.", edited.read_text())

    def test_force_discards_a_local_edit(self):
        self.sync()
        edited = self.project / ".agents/agents/developer.md"
        edited.write_text(edited.read_text() + "\nA local rule.\n")
        self.assertEqual(0, self.sync("--force").returncode)
        self.assertNotIn("A local rule.", edited.read_text())

    def test_file_dropped_from_the_kit_is_removed(self):
        self.sync()
        lock_path = self.project / ".agents/kit.lock"
        lock = json.loads(lock_path.read_text())
        stale = self.project / ".agents/references/retired.md"
        stale.write_text("old\n")
        lock["files"]["references/retired.md"] = check_kit.file_hash(stale)
        lock_path.write_text(json.dumps(lock))
        self.assertEqual(0, self.sync().returncode)
        self.assertFalse(stale.exists())

    def test_check_reports_an_unsynced_project(self):
        result = self.sync("--check")
        self.assertEqual(1, result.returncode)
        self.assertIn("out of sync", result.stdout)

    def test_not_a_repository(self):
        with tempfile.TemporaryDirectory() as other:
            result = subprocess.run([sys.executable, str(SYNC), other], capture_output=True, text=True)
        self.assertEqual(2, result.returncode)


if __name__ == "__main__":
    unittest.main()
