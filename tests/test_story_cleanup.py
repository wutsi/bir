"""Tests for story-cleanup.sh: a shipped story's worktree and local branch go, never by force, and the result is proven."""

import subprocess
import tempfile
import unittest
from pathlib import Path

BIR = Path(__file__).resolve().parents[1]
SCRIPT = BIR / "kit/scripts/story-cleanup.sh"


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True).stdout


class StoryCleanupTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.main = Path(self.tmp.name) / "main"
        self.main.mkdir()
        git(self.main, "init", "-q", "-b", "main")
        git(self.main, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "init")
        self.tree = Path(self.tmp.name) / "story"
        git(self.main, "worktree", "add", "-q", str(self.tree), "-b", "feat/42-x")

    def tearDown(self):
        self.tmp.cleanup()

    def cleanup(self, cwd=None, branch="feat/42-x"):
        return subprocess.run(["bash", str(SCRIPT), branch], cwd=cwd or self.main, capture_output=True, text=True)

    def test_removes_the_worktree_and_the_branch(self):
        result = self.cleanup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.tree.exists())
        self.assertEqual(git(self.main, "branch", "--list", "feat/42-x"), "")
        self.assertNotIn("feat/42-x", git(self.main, "worktree", "list"))

    def test_a_dirty_worktree_is_kept_and_exits_2(self):
        (self.tree / "wip.txt").write_text("x")
        result = self.cleanup()
        self.assertEqual(result.returncode, 2)
        self.assertTrue((self.tree / "wip.txt").exists())
        self.assertIn("feat/42-x", git(self.main, "branch", "--list", "feat/42-x"))

    def test_a_vanished_worktree_directory_is_pruned(self):
        subprocess.run(["rm", "-rf", str(self.tree)], check=True)
        result = self.cleanup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(self.main, "branch", "--list", "feat/42-x"), "")

    def test_only_a_branch_left_is_deleted(self):
        git(self.main, "worktree", "remove", str(self.tree))
        self.assertEqual(self.cleanup().returncode, 0)
        self.assertEqual(git(self.main, "branch", "--list", "feat/42-x"), "")

    def test_nothing_left_is_done(self):
        self.cleanup()
        self.assertEqual(self.cleanup().returncode, 0)

    def test_refuses_to_run_inside_the_story_worktree(self):
        result = self.cleanup(cwd=self.tree)
        self.assertEqual(result.returncode, 4)
        self.assertTrue(self.tree.exists())


if __name__ == "__main__":
    unittest.main()
