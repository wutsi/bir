"""Tests for sprint-watchdog.py: a deadline per phase, progress read from git, and one verdict per phase past due."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIR = Path(__file__).resolve().parents[1]
SCRIPT = BIR / "kit/scripts/sprint-watchdog.py"
MIN = 60


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True).stdout


class WatchdogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        self.commit(self.repo, "init")
        self.tree = Path(self.tmp.name) / "story"
        git(self.repo, "worktree", "add", "-q", str(self.tree), "-b", "feat/42-x")

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, cwd, message):
        git(cwd, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", message)

    def run_dog(self, *args, now):
        result = subprocess.run([sys.executable, str(SCRIPT), *args, "--now", str(now)], cwd=self.repo,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip().splitlines()

    def start(self, story="42", now=0, **extra):
        args = ["start", "s1", story, "--agent", "developer", "--session", "a-1", "--minutes", "15"]
        if extra.get("branch", "feat/42-x"):
            args += ["--branch", extra.get("branch", "feat/42-x")]
        if extra.get("worktree", str(self.tree)):
            args += ["--worktree", extra.get("worktree", str(self.tree))]
        return self.run_dog(*args, now=now)

    def check(self, now, *statuses):
        args = ["check", "s1"]
        for status in statuses:
            args += ["--status", status]
        return self.run_dog(*args, now=now)

    def test_start_sets_the_alarm_at_the_deadline(self):
        self.assertEqual(self.start(now=0), ["alarm 900"])

    def test_a_phase_before_its_deadline_gives_no_verdict(self):
        self.start(now=0)
        self.assertEqual(self.check(10 * MIN, "42=running"), ["alarm 300"])

    def test_the_alarm_is_the_earliest_deadline_and_at_least_a_minute(self):
        self.start("42", now=0)
        self.start("43", now=10 * MIN, branch="", worktree="")
        self.assertEqual(self.check(14 * MIN + 30, "42=running", "43=running"), ["alarm 60"])

    def test_finished_without_a_report_is_resumed(self):
        self.start(now=0)
        self.assertEqual(self.check(16 * MIN, "42=finished"), ["42 resume developer a-1", "alarm 900"])

    def test_a_commit_is_progress(self):
        self.start(now=0)
        self.commit(self.tree, "wip")
        self.assertEqual(self.check(16 * MIN, "42=running"), ["42 alive developer a-1", "alarm 900"])

    def test_a_changed_file_is_progress(self):
        self.start(now=0)
        (self.tree / "new.txt").write_text("x")
        self.assertEqual(self.check(16 * MIN, "42=unknown")[0], "42 alive developer a-1")

    def test_running_and_silent_for_two_deadlines_is_stuck(self):
        self.start(now=0)
        self.assertEqual(self.check(16 * MIN, "42=running")[0], "42 wait developer a-1")
        self.assertEqual(self.check(32 * MIN, "42=running")[0], "42 stuck developer a-1")
        self.assertEqual(self.check(48 * MIN, "42=running")[0], "42 stuck developer a-1")

    def test_progress_resets_the_silent_count(self):
        self.start(now=0)
        self.check(16 * MIN, "42=running")
        self.commit(self.tree, "wip")
        self.assertEqual(self.check(32 * MIN, "42=running")[0], "42 alive developer a-1")
        self.assertEqual(self.check(48 * MIN, "42=running")[0], "42 wait developer a-1")

    def test_unknown_and_silent_for_two_deadlines_is_resumed(self):
        self.start(now=0)
        self.assertEqual(self.check(16 * MIN, "42=unknown")[0], "42 wait developer a-1")
        self.assertEqual(self.check(32 * MIN, "42=unknown")[0], "42 resume developer a-1")

    def test_unknown_and_silent_with_nothing_to_watch_is_stuck_not_resumed(self):
        self.start(now=0, branch="", worktree="")
        self.assertEqual(self.check(16 * MIN, "42=unknown")[0], "42 wait developer a-1")
        self.assertEqual(self.check(32 * MIN, "42=unknown")[0], "42 stuck developer a-1")

    def test_finished_with_nothing_to_watch_is_still_resumed(self):
        self.start(now=0, branch="", worktree="")
        self.assertEqual(self.check(16 * MIN, "42=finished")[0], "42 resume developer a-1")

    def test_a_status_not_given_is_unknown(self):
        self.start(now=0)
        self.check(16 * MIN)
        self.assertEqual(self.check(32 * MIN)[0], "42 resume developer a-1")

    def test_end_removes_the_phase(self):
        self.start(now=0)
        self.assertEqual(self.run_dog("end", "s1", "42", now=MIN), ["alarm none"])
        self.assertEqual(self.check(16 * MIN), ["alarm none"])

    def test_a_restart_replaces_the_phase(self):
        self.start(now=0)
        self.check(16 * MIN, "42=running")
        self.start(now=20 * MIN)
        self.assertEqual(self.check(36 * MIN, "42=running")[0], "42 wait developer a-1")

    def test_a_reset_forgets_every_phase(self):
        self.start(now=0)
        self.assertEqual(self.run_dog("reset", "s1", now=MIN), ["alarm none"])

    def test_sprints_do_not_share_their_phases(self):
        self.start(now=0)
        self.assertEqual(self.run_dog("check", "s2", now=16 * MIN), ["alarm none"])


if __name__ == "__main__":
    unittest.main()
