"""Tests for record.py: publishing `.bir/` paths to the bir branch, fetching and listing them, on a scratch remote."""

import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BIR = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("record", BIR / "kit/scripts/record.py")
record = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(record)

GIT_ENV = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
}
SPRINT = ".bir/sprints/2026-12-19-checkout"


class RecordTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.local = self.tmp / "local"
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

    def write(self, path, text="x\n", root=None):
        file = (root or self.local) / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)
        return file

    def args(self, root=None, **values):
        values = {"trailer": "AI-Agent: ship-sprint", "message": None, **values}
        return mock.Mock(repo="o/r", remote=str(self.remote), root=str(root or self.local), **values)

    def publish(self, *paths, **values):
        return record.publish(self.args(path=list(paths), **values))

    def git(self, *args):
        return subprocess.run(["git", "--git-dir", str(self.remote), *args], capture_output=True, text=True,
                              check=True).stdout

    def files(self):
        return set(self.git("ls-tree", "-r", "--name-only", "bir").split())

    def commits(self):
        return self.git("rev-list", "bir").split()

    def sprint(self):
        self.write(f"{SPRINT}/run.md", "# Sprint\n")
        self.write(f"{SPRINT}/events.log", "a\n")

    def test_first_publish_creates_the_orphan_branch_at_the_same_path(self):
        self.sprint()
        self.assertEqual(0, self.publish(SPRINT))
        self.assertEqual({f"{SPRINT}/run.md", f"{SPRINT}/events.log"}, self.files())
        self.assertEqual(1, len(self.commits()))
        message = self.git("log", "-1", "--format=%B", "bir")
        self.assertIn(f"Bir-Record: {SPRINT}", message)
        self.assertIn("AI-Agent: ship-sprint", message)

    def test_publish_adds_a_commit_and_never_rewrites(self):
        self.sprint()
        self.publish(SPRINT)
        first = self.git("rev-parse", "bir").strip()
        self.write(f"{SPRINT}/events.log", "a\nb\n")
        self.publish(SPRINT)
        self.assertEqual(first, self.git("rev-parse", "bir^").strip())
        self.assertEqual("a\nb\n", self.git("show", f"bir:{SPRINT}/events.log"))

    def test_a_folder_is_published_recursively_and_replaces_its_copy(self):
        self.write(".bir/prd/001-search/README.md")
        self.write(".bir/prd/001-search/prototype/index.html")
        self.write(".bir/prd/001-search/old.md")
        self.publish(".bir/prd/001-search")
        (self.local / ".bir/prd/001-search/old.md").unlink()
        self.publish(".bir/prd/001-search")
        self.assertEqual({".bir/prd/001-search/README.md", ".bir/prd/001-search/prototype/index.html"}, self.files())

    def test_a_file_is_published_alone_and_the_rest_is_kept(self):
        self.write(".bir/plans/12-a.md", "a\n")
        self.write(".bir/plans/13-b.md", "b\n")
        self.publish(".bir/plans/12-a.md")
        self.publish(".bir/plans/13-b.md")
        self.write(".bir/plans/12-a.md", "a2\n")
        self.publish(".bir/plans/12-a.md")
        self.assertEqual({".bir/plans/12-a.md", ".bir/plans/13-b.md"}, self.files())
        self.assertEqual("a2\n", self.git("show", "bir:.bir/plans/12-a.md"))

    def test_several_paths_go_in_one_commit(self):
        self.write(".bir/plans/12-a.md")
        self.write(".bir/prd/001-search/README.md")
        self.publish(".bir/plans/12-a.md", ".bir/prd/001-search/README.md", message="analyst: plan #12")
        self.assertEqual(1, len(self.commits()))
        self.assertTrue(self.git("log", "-1", "--format=%B", "bir").startswith("analyst: plan #12"))

    def test_hidden_files_are_never_published(self):
        self.sprint()
        self.write(f"{SPRINT}/.scratch")
        self.write(f"{SPRINT}/.cache/x")
        self.publish(SPRINT)
        self.assertFalse(any("/." in n for n in self.files()))

    def test_paths_outside_the_records_are_refused(self):
        for path in ("docs/prd/x.md", ".bir", ".bir/../x", ".bir/demos/123", "/etc/passwd"):
            with self.subTest(path=path), self.assertRaises(record.RecordError):
                record.record_path(path)
        self.assertEqual(".bir/plans/1-a.md", record.record_path("./.bir/plans/1-a.md"))

    def demo_run(self, story, target, run):
        path = f".bir/demos/{story}/{target}/{run}"
        self.write(f"{path}/images/AC1-1-mobile.webp", f"{story}{target}{run}")
        self.write(f"{path}/index.html")
        self.write(f"{path}/.private/s/secrets.env", "DEMO_PASSWORD=p\n")
        return path

    def test_a_demo_is_published_one_run_at_a_time(self):
        for path in (".bir/demos", ".bir/demos/123", ".bir/demos/123/test", ".bir/demos/123/test/r1/images"):
            with self.subTest(path=path), self.assertRaisesRegex(record.RecordError, "one demo run"):
                record.record_path(path)
        self.assertEqual(".bir/demos/123/test/r1", record.record_path(".bir/demos/123/test/r1/"))

    def test_a_demo_run_replaces_the_older_run_of_its_story_and_target_only(self):
        for story, target, run in ((123, "test", "r1"), (123, "local", "l1"), (124, "test", "r1"), (123, "test", "r2")):
            self.publish(self.demo_run(story, target, run))
        names = self.files()
        self.assertFalse(any(n.startswith(".bir/demos/123/test/r1/") for n in names))
        self.assertIn(".bir/demos/123/test/r2/images/AC1-1-mobile.webp", names)
        self.assertIn(".bir/demos/123/local/l1/index.html", names)
        self.assertIn(".bir/demos/124/test/r1/index.html", names)
        self.assertFalse(any(".private" in n for n in names))
        self.assertEqual(4, len(self.commits()))

    def test_a_demo_run_leaves_the_other_records_alone(self):
        self.sprint()
        self.publish(SPRINT)
        self.publish(self.demo_run(123, "test", "r1"))
        self.assertIn(f"{SPRINT}/run.md", self.files())

    def test_a_missing_local_path_is_refused_and_nothing_is_published(self):
        with self.assertRaisesRegex(record.RecordError, "no such file or folder"):
            self.publish(".bir/plans/12-a.md")
        self.assertEqual("", self.git("branch", "--list", "bir"))

    def test_a_branch_bir_did_not_write_is_never_touched(self):
        work = self.tmp / "someone"
        subprocess.run(["git", "init", "--quiet", str(work)], check=True)
        (work / "x.txt").write_text("theirs\n")
        subprocess.run(["git", "-C", str(work), "add", "x.txt"], check=True)
        subprocess.run(["git", "-C", str(work), "commit", "--quiet", "-m", "theirs"], check=True)
        subprocess.run(["git", "-C", str(work), "push", "--quiet", str(self.remote), "HEAD:refs/heads/bir"], check=True)
        self.sprint()
        with self.assertRaisesRegex(record.RecordError, "not written by bir"):
            self.publish(SPRINT)
        self.assertEqual({"x.txt"}, self.files())

    def test_fetch_restores_a_folder_or_a_file(self):
        self.sprint()
        self.write(".bir/plans/12-a.md", "plan\n")
        self.publish(SPRINT, ".bir/plans/12-a.md")
        other = self.tmp / "other"
        self.assertEqual(0, record.fetch(self.args(root=other, path=SPRINT)))
        self.assertEqual("# Sprint\n", (other / SPRINT / "run.md").read_text())
        record.fetch(self.args(root=other, path=".bir/plans/12-a.md"))
        self.assertEqual("plan\n", (other / ".bir/plans/12-a.md").read_text())

    def test_fetch_never_overwrites_a_local_record(self):
        self.sprint()
        self.publish(SPRINT)
        with self.assertRaisesRegex(record.RecordError, "never overwritten"):
            record.fetch(self.args(path=SPRINT))

    def test_fetch_of_an_unpublished_path_fails(self):
        with self.assertRaisesRegex(record.RecordError, "not published"):
            record.fetch(self.args(root=self.tmp / "x", path=SPRINT))

    def test_list_names_what_is_directly_under_a_folder(self):
        self.sprint()
        self.write(".bir/sprints/2026-12-01-search/run.md")
        self.publish(SPRINT, ".bir/sprints/2026-12-01-search")
        record.list_records(self.args(path=".bir/sprints"))
        self.assertEqual(["2026-12-01-search", "2026-12-19-checkout"], json.loads(self.printed.call_args[0][0]))


if __name__ == "__main__":
    unittest.main()
