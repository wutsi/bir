"""Tests for contradictions.py: one log per repository, one entry per statement, and what the user refused."""

import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "kit/scripts/contradictions.py"
WRONG = ("--file", "ARCHITECTURE.md", "--line", "3", "--what", "api calls Stripe directly", "--by", "developer")


class ContradictionsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name).resolve() / "repo"
        self.repo.mkdir()
        (self.repo / "ARCHITECTURE.md").write_text("# Architecture\n\n- `web` calls `api`.\n- `api` owns the database.\n")
        (self.repo / "GLOSSARY.md").write_text("**Order**: what a customer places.\n")
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x")
        self.log = self.repo / ".bir/contradictions.jsonl"

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)

    def call(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd or self.repo, capture_output=True, text=True)

    def ok(self, *args, cwd=None):
        result = self.call(*args, cwd=cwd)
        self.assertEqual(0, result.returncode, result.stderr)
        return result.stdout.strip()

    def entries(self, *args):
        return [json.loads(line) for line in self.ok("list", *args).splitlines()]

    def test_an_entry_holds_the_documents_own_text(self):
        self.assertRegex(self.ok("add", *WRONG, "--code", "src/Pay.kt:40", "--story", "#42"), r"^logged [0-9a-f]{8}$")
        entry, = self.entries()
        self.assertEqual("- `web` calls `api`.", entry["says"])
        self.assertEqual(("src/Pay.kt:40", [42], "open"), (entry["code"], entry["stories"], entry["status"]))

    def test_a_worktree_logs_in_the_main_checkout(self):
        tree = self.repo / ".worktrees/a"
        self.git("worktree", "add", "-q", "--detach", str(tree))
        self.ok("add", *WRONG, cwd=tree)
        self.git("worktree", "remove", str(tree))
        self.assertEqual(1, len(self.entries()))

    def test_the_same_line_is_logged_once_even_after_it_moved(self):
        first = self.ok("add", *WRONG, "--story", "42").split()[1]
        path = self.repo / "ARCHITECTURE.md"
        path.write_text("intro\n" + path.read_text())
        again = self.ok("add", "--file", "ARCHITECTURE.md", "--line", "4", "--what", "other words", "--by", "reviewer",
                        "--story", "43")
        self.assertEqual(f"known {first}", again)
        self.assertEqual([42, 43], self.entries()[0]["stories"])

    def test_a_refused_entry_is_not_suggested_again(self):
        key = self.ok("add", *WRONG).split()[1]
        self.ok("keep", key)
        self.assertEqual(f"kept {key}", self.ok("add", *WRONG))
        self.assertEqual([], self.entries())
        self.assertEqual(1, len(self.entries("--status", "kept")))

    def test_a_refused_line_never_logged_before_is_logged_as_kept(self):
        self.assertTrue(self.ok("add", *WRONG, "--kept").startswith("kept "))
        self.assertEqual([], self.entries())

    def test_what_waits_for_a_merge_opens_once_its_story_merged(self):
        def term(name, *more):
            return self.ok("add", "--file", "GLOSSARY.md", "--missing", name, "--what", "a new term", "--by", "analyst", *more)
        term("Pickup slot", "--story", "42", "--after-merge")
        term("Baker", "--story", "43", "--after-merge")
        self.assertEqual([], self.entries())
        self.assertEqual(2, len(self.entries("--status", "pending")))
        self.ok("merged", "#42")
        self.assertEqual(["Pickup slot"], [entry["missing"] for entry in self.entries()])
        term("Baker")
        self.assertEqual(["Pickup slot", "Baker"], [entry["missing"] for entry in self.entries()])

    def test_a_merge_never_reopens_what_the_user_refused(self):
        key = self.ok("add", *WRONG, "--story", "42", "--after-merge").split()[1]
        self.ok("keep", key)
        self.ok("merged", "42")
        self.assertEqual([], self.entries())

    def test_a_merge_with_no_log_creates_none(self):
        self.ok("merged", "42")
        self.assertFalse(self.log.parent.exists())

    def test_close_removes_an_entry_and_can_run_twice(self):
        key = self.ok("add", *WRONG).split()[1]
        self.ok("close", key)
        self.ok("close", key)
        self.assertEqual([], self.entries("--status", "all"))

    def test_list_takes_files(self):
        self.ok("add", *WRONG)
        self.assertEqual([], self.entries("--file", "GLOSSARY.md", "DESIGN.md"))
        self.assertEqual(1, len(self.entries("--file", "ARCHITECTURE.md")))

    def test_a_missing_document_is_skipped(self):
        out = self.ok("add", "--file", "DESIGN.md", "--missing", "Chip", "--what", "x", "--by", "reviewer")
        self.assertTrue(out.startswith("skipped:"))
        self.assertFalse(self.log.exists())

    def test_bad_input_changes_nothing(self):
        for args in ((*WRONG, "--after-merge"),
                     ("--file", "ARCHITECTURE.md", "--line", "2", "--what", "x", "--by", "x"),
                     ("--file", "ARCHITECTURE.md", "--line", "99", "--what", "x", "--by", "x"),
                     ("--file", "README.md", "--line", "1", "--what", "x", "--by", "x")):
            self.assertEqual(2, self.call("add", *args).returncode, args)
        self.assertEqual(2, self.call("keep", "nope").returncode)
        self.assertEqual([], self.entries("--status", "all"))

    def test_a_broken_log_is_reported_and_never_overwritten(self):
        self.log.parent.mkdir()
        self.log.write_text("not json\n")
        result = self.call("add", *WRONG)
        self.assertEqual(2, result.returncode)
        self.assertIn("contradictions.jsonl:1", result.stderr)
        self.assertEqual("not json\n", self.log.read_text())

    def test_parallel_writers_lose_nothing(self):
        def one(n):
            return self.call("add", "--file", "GLOSSARY.md", "--missing", f"Term {n}", "--what", "x", "--by", "analyst")
        with ThreadPoolExecutor(6) as pool:
            self.assertEqual({0}, {r.returncode for r in pool.map(one, range(18))})
        self.assertEqual(18, len(self.entries()))


if __name__ == "__main__":
    unittest.main()
