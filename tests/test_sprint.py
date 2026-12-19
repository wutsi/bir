"""Tests for sprint.py: publishing a sprint folder to the bir branch, fetching it back, on a scratch remote."""

import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BIR = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("sprint", BIR / "kit/scripts/sprint.py")
sprint = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sprint)

GIT_ENV = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
}


class SprintRecordTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.remote = self.tmp / "remote.git"
        subprocess.run(["git", "init", "--quiet", "--bare", str(self.remote)], check=True)
        self._env = mock.patch.dict(os.environ, GIT_ENV)
        self._env.start()
        self._out = mock.patch("builtins.print")
        self.printed = self._out.start()

    def tearDown(self):
        self._out.stop()
        self._env.stop()
        self._tmp.cleanup()

    def folder(self, sprint_id="2026-12-19-checkout", **files):
        path = self.tmp / "local/.bir/sprints" / sprint_id
        path.mkdir(parents=True, exist_ok=True)
        for name, text in (files or {"run.md": "# Sprint\n", "events.log": "a\n"}).items():
            (path / name).write_text(text)
        return path

    def args(self, **values):
        return mock.Mock(repo="o/r", remote=str(self.remote), trailer="AI-Agent: ship-sprint", **values)

    def git(self, *args):
        return subprocess.run(["git", "--git-dir", str(self.remote), *args], capture_output=True, text=True,
                              check=True).stdout

    def files(self):
        return set(self.git("ls-tree", "-r", "--name-only", "bir").split())

    def test_first_publish_creates_the_orphan_branch(self):
        self.assertEqual(0, sprint.publish(self.args(dir=str(self.folder()))))
        self.assertEqual({"sprints/2026-12-19-checkout/run.md", "sprints/2026-12-19-checkout/events.log"}, self.files())
        self.assertEqual(1, len(self.git("rev-list", "bir").split()))
        message = self.git("log", "-1", "--format=%B", "bir")
        self.assertIn("Bir-Record: sprints/2026-12-19-checkout", message)
        self.assertIn("AI-Agent: ship-sprint", message)

    def test_publish_adds_a_commit_and_never_rewrites(self):
        folder = self.folder()
        sprint.publish(self.args(dir=str(folder)))
        first = self.git("rev-parse", "bir").strip()
        (folder / "events.log").write_text("a\nb\n")
        sprint.publish(self.args(dir=str(folder)))
        self.assertEqual(first, self.git("rev-parse", "bir^").strip())
        self.assertEqual("a\nb\n", self.git("show", "bir:sprints/2026-12-19-checkout/events.log"))

    def test_publish_keeps_the_other_sprints(self):
        sprint.publish(self.args(dir=str(self.folder("2026-12-01-search"))))
        sprint.publish(self.args(dir=str(self.folder())))
        self.assertIn("sprints/2026-12-01-search/run.md", self.files())
        self.assertIn("sprints/2026-12-19-checkout/run.md", self.files())

    def test_a_file_removed_locally_leaves_the_published_folder(self):
        folder = self.folder(**{"run.md": "x", "events.log": "a\n", "stale.md": "old"})
        sprint.publish(self.args(dir=str(folder)))
        (folder / "stale.md").unlink()
        sprint.publish(self.args(dir=str(folder)))
        self.assertNotIn("sprints/2026-12-19-checkout/stale.md", self.files())

    def test_hidden_files_and_subfolders_are_never_published(self):
        folder = self.folder()
        (folder / ".scratch").write_text("x")
        (folder / "sub").mkdir()
        (folder / "sub/x.md").write_text("x")
        sprint.publish(self.args(dir=str(folder)))
        self.assertFalse(any(".scratch" in n or "/sub/" in n for n in self.files()))

    def test_rejects_a_folder_that_is_not_a_sprint_id(self):
        with self.assertRaisesRegex(sprint.SprintError, "not a sprint id"):
            sprint.publish(self.args(dir=str(self.folder("checkout"))))

    def test_a_branch_bir_did_not_write_is_never_touched(self):
        work = self.tmp / "someone"
        subprocess.run(["git", "init", "--quiet", str(work)], check=True)
        (work / "x.txt").write_text("theirs\n")
        subprocess.run(["git", "-C", str(work), "add", "x.txt"], check=True)
        subprocess.run(["git", "-C", str(work), "commit", "--quiet", "-m", "theirs"], check=True)
        subprocess.run(["git", "-C", str(work), "push", "--quiet", str(self.remote), "HEAD:refs/heads/bir"], check=True)
        with self.assertRaisesRegex(sprint.SprintError, "not written by bir"):
            sprint.publish(self.args(dir=str(self.folder())))
        self.assertEqual({"x.txt"}, self.files())

    def test_fetch_restores_a_published_folder(self):
        sprint.publish(self.args(dir=str(self.folder(**{"run.md": "# Sprint\n", "events.log": "a\n"}))))
        into = self.tmp / "other/.bir/sprints"
        self.assertEqual(0, sprint.fetch(self.args(id="2026-12-19-checkout", into=str(into))))
        self.assertEqual("# Sprint\n", (into / "2026-12-19-checkout/run.md").read_text())
        self.assertEqual("a\n", (into / "2026-12-19-checkout/events.log").read_text())

    def test_fetch_never_overwrites_a_local_folder(self):
        sprint.publish(self.args(dir=str(self.folder())))
        into = self.folder().parent
        with self.assertRaisesRegex(sprint.SprintError, "never overwritten"):
            sprint.fetch(self.args(id="2026-12-19-checkout", into=str(into)))

    def test_fetch_of_an_unpublished_sprint_fails(self):
        with self.assertRaisesRegex(sprint.SprintError, "not published"):
            sprint.fetch(self.args(id="2026-12-19-checkout", into=str(self.tmp / "x")))

    def test_list_names_each_sprint(self):
        sprint.publish(self.args(dir=str(self.folder("2026-12-01-search"))))
        sprint.publish(self.args(dir=str(self.folder())))
        sprint.list_sprints(self.args())
        self.assertEqual(["2026-12-01-search", "2026-12-19-checkout"], json.loads(self.printed.call_args[0][0]))


if __name__ == "__main__":
    unittest.main()
