"""Tests for ordered-files.py: a version the branch adds that the default branch took, though git sees no conflict."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIR = Path(__file__).resolve().parents[1]
SCRIPT = BIR / "kit/scripts/ordered-files.py"
DIR = "app/db/migration"
GLOB = "**/db/migration/V*__*.sql"
VERSION = "^V([0-9._]+)__"
ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


class OrderedFilesTest(unittest.TestCase):
    """`main` and `story` both start from a commit holding V41; each test adds files to one or the other."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.git("init", "-q", "-b", "main")
        self.add(f"{DIR}/V41__init.sql")
        self.git("branch", "story")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, env=ENV, check=True, capture_output=True, text=True)

    def add(self, *paths):
        for path in paths:
            (self.repo / path).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / path).write_text(f"-- {path}\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "change")

    def commit(self, branch, *paths):
        self.git("checkout", "-q", branch)
        self.add(*paths)

    def check(self, *extra, paths=(GLOB,), version=VERSION, head=("--head", "story")):
        args = ["check", "--base", "main", *head, "--version", version]
        for path in paths:
            args += ["--paths", path]
        result = subprocess.run([sys.executable, str(SCRIPT), *args, *extra], cwd=self.repo, env=ENV,
                                capture_output=True, text=True)
        return result.returncode, result.stdout.strip().splitlines(), result.stderr

    def test_the_next_free_version_is_clear(self):
        self.commit("main", f"{DIR}/V42__a.sql")
        self.commit("story", f"{DIR}/V43__b.sql")
        code, lines, err = self.check()
        self.assertEqual((code, lines), (0, ["clear"]), err)

    def test_a_version_the_default_branch_took_is_a_collision(self):
        self.commit("main", f"{DIR}/V42__a.sql")
        self.commit("story", f"{DIR}/V42__b.sql")
        self.git("merge-tree", "--write-tree", "main", "story")  # exits 0: git sees no conflict
        code, lines, err = self.check()
        self.assertEqual(code, 1, err)
        self.assertEqual(lines, [f"taken {DIR}/V42__b.sql by {DIR}/V42__a.sql", "collision"])

    def test_two_spellings_of_one_version_collide(self):
        self.commit("main", f"{DIR}/V42__a.sql", f"{DIR}/V43_1__c.sql")
        self.commit("story", f"{DIR}/V042.0__b.sql", f"{DIR}/V43.1__d.sql")
        code, lines, err = self.check()
        self.assertEqual(code, 1, err)
        self.assertEqual(len([line for line in lines if line.startswith("taken ")]), 2)

    def test_versions_compare_as_numbers(self):
        self.commit("main", f"{DIR}/V99__a.sql")
        self.commit("story", f"{DIR}/V100__b.sql")
        self.assertEqual(self.check()[0], 0)

    def test_a_version_below_the_latest_is_a_collision(self):
        self.commit("main", f"{DIR}/V43__a.sql")
        self.commit("story", f"{DIR}/V42__b.sql")
        code, lines, err = self.check()
        self.assertEqual(code, 1, err)
        self.assertEqual(lines, [f"behind {DIR}/V42__b.sql latest {DIR}/V43__a.sql", "collision"])

    def test_any_order_allows_a_version_below_the_latest(self):
        self.commit("main", f"{DIR}/V43__a.sql")
        self.commit("story", f"{DIR}/V42__b.sql")
        self.assertEqual(self.check("--any-order")[0], 0)

    def test_any_order_still_refuses_a_taken_version(self):
        self.commit("main", f"{DIR}/V42__a.sql")
        self.commit("story", f"{DIR}/V42__b.sql")
        self.assertEqual(self.check("--any-order")[0], 1)

    def test_folders_of_one_entry_are_one_sequence(self):
        self.commit("main", "billing/db/migration/V42__a.sql")
        self.commit("story", f"{DIR}/V42__b.sql")
        code, lines, err = self.check()
        self.assertEqual(code, 1, err)
        self.assertEqual(lines, [f"taken {DIR}/V42__b.sql by billing/db/migration/V42__a.sql", "collision"])

    def test_one_entry_spans_folders_of_a_version_space(self):
        migration = "modules/server/src/main/resources/db/migration"
        self.commit("main", f"{migration}/test/V65_0__qa.sql")
        self.commit("story", f"{migration}/common/V65_0__earned.sql")
        code, lines, err = self.check(paths=(f"{migration}/**/V*__*.sql",))
        self.assertEqual(code, 1, err)
        self.assertEqual(lines, [
            f"taken {migration}/common/V65_0__earned.sql by {migration}/test/V65_0__qa.sql",
            "collision",
        ])

    def test_a_separate_entry_is_its_own_sequence(self):
        self.commit("main", "billing/db/migration/V42__a.sql")
        self.commit("story", f"{DIR}/V42__b.sql")
        code, lines, err = self.check(paths=(f"{DIR}/V*__*.sql",))
        self.assertEqual((code, lines), (0, ["clear"]), err)

    def test_a_pair_sharing_one_version_is_not_a_collision(self):
        self.commit("story", "migrations/000042_b.up.sql", "migrations/000042_b.down.sql")
        self.assertEqual(self.check(paths=("migrations/*.sql",), version="^([0-9]+)_")[0], 0)

    def test_a_file_the_branch_renames_does_not_collide_with_itself(self):
        self.git("checkout", "-q", "story")
        self.git("mv", f"{DIR}/V41__init.sql", f"{DIR}/V41__start.sql")
        self.git("commit", "-qm", "rename")
        self.assertEqual(self.check()[0], 0)

    def test_several_globs_are_one_rule(self):
        self.commit("main", "a/V1__a.sql", "b/V1__a.sql")
        self.commit("story", "b/V1__b.sql")
        self.assertEqual(self.check(paths=("a/V*.sql", "b/V*.sql"))[0], 1)

    def test_a_staged_merge_shows_the_collision_then_the_renumbering(self):
        self.commit("main", f"{DIR}/V42__a.sql")
        self.commit("story", f"{DIR}/V42__b.sql")
        self.git("merge", "--no-commit", "main")
        self.assertEqual(self.check(head=("--index",))[0], 1)
        self.git("mv", f"{DIR}/V42__b.sql", f"{DIR}/V43__b.sql")
        code, lines, err = self.check(head=("--index",))
        self.assertEqual((code, lines), (0, ["clear"]), err)

    def test_the_index_is_refused_before_the_base_is_merged(self):
        self.commit("main", f"{DIR}/V42__a.sql")
        self.commit("story", f"{DIR}/V42__b.sql")
        code, _, err = self.check(head=("--index",))
        self.assertEqual(code, 2)
        self.assertIn("merge main first", err)

    def test_a_pattern_that_reads_no_version_is_an_error_not_clear(self):
        self.commit("story", f"{DIR}/V42__b.sql")
        for version in ("^X([0-9]+)", "^V[0-9]+__", "^V([0-9]+", "^V[0-9]+__(.*)"):
            with self.subTest(version):
                code, lines, err = self.check(version=version)
                self.assertEqual((code, lines), (2, []))
                self.assertTrue(err.startswith("ordered-files: "), err)

    def test_an_unknown_ref_is_an_error(self):
        code, _, err = self.check(head=("--head", "nope"))
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("ordered-files: "), err)


if __name__ == "__main__":
    unittest.main()
