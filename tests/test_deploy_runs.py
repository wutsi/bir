"""Tests for deploy-runs.py: which runs a merge started, the restart cap, and the verdict line the deployer acts on."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fake_gh  # noqa: E402
from fake_gh import reply  # noqa: E402

BIR = Path(__file__).resolve().parents[1]
SCRIPT = BIR / "kit/scripts/deploy-runs.py"
LIST = "api repos/{owner}/{repo}/actions/runs?head_sha=abc"


def run(id_, path=".github/workflows/deploy.yml", status="completed", conclusion="success", attempt=1):
    return {"id": id_, "path": path, "name": Path(path).stem, "status": status, "conclusion": conclusion,
            "run_attempt": attempt, "html_url": f"https://gh/runs/{id_}"}


def listing(*runs):
    return reply(json.dumps({"workflow_runs": list(runs)}))


def view(status="completed", conclusion="success", attempt=1):
    return reply(json.dumps({"status": status, "conclusion": conclusion, "attempt": attempt}))


class DeployRunsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fake = Path(self.tmp.name) / "bin"

    def tearDown(self):
        self.tmp.cleanup()

    def watch(self, rules, *extra):
        env = fake_gh.install(self.fake, rules)
        args = ["watch", "--sha", "abc", "--pr", "7", "--footer", "-- deployer", "--interval", "0", *extra]
        result = subprocess.run([sys.executable, str(SCRIPT), *args], env=env, capture_output=True, text=True)
        return result, result.stdout.strip().splitlines()[-1] if result.stdout.strip() else ""

    def calls(self, *prefix):
        return [call for call in fake_gh.calls(self.fake) if call[: len(prefix)] == list(prefix)]

    def test_all_green_lists_each_run_with_its_attempt(self):
        result, verdict = self.watch([(LIST, [listing(run(1), run(2, ".github/workflows/pages.yml"))])])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(verdict, "green https://gh/runs/1@1 https://gh/runs/2@1")

    def test_no_run_after_a_stable_listing_is_none(self):
        result, verdict = self.watch([(LIST, [listing()])])
        self.assertEqual((result.returncode, verdict), (0, "none"))

    def test_waits_for_the_set_to_settle(self):
        rules = [(LIST, [listing(run(1)), listing(run(1), run(2)), listing(run(1), run(2))])]
        result, verdict = self.watch(rules)
        self.assertEqual(verdict, "green https://gh/runs/1@1 https://gh/runs/2@1")
        self.assertEqual(len(self.calls("api")), 3)

    def test_waits_for_every_configured_workflow(self):
        late = run(2, ".github/workflows/pages.yml")
        rules = [(LIST, [listing(run(1)), listing(run(1)), listing(run(1), late), listing(run(1), late)])]
        result, verdict = self.watch(rules, "--workflows", ".github/workflows/deploy.yml,.github/workflows/pages.yml")
        self.assertEqual(verdict, "green https://gh/runs/1@1 https://gh/runs/2@1")

    def test_keeps_only_the_configured_workflows(self):
        rules = [(LIST, [listing(run(1), run(2, ".github/workflows/lint.yml", conclusion="failure"))])]
        result, verdict = self.watch(rules, "--workflows", ".github/workflows/deploy.yml")
        self.assertEqual(verdict, "green https://gh/runs/1@1")

    def test_a_set_that_never_settles_is_unstable(self):
        changing = [listing(*[run(i) for i in range(1, n + 2)]) for n in range(12)]
        result, verdict = self.watch([(LIST, changing)], "--tries", "10")
        self.assertEqual((result.returncode, verdict), (2, "unstable"))

    def test_a_failed_listing_is_a_retry(self):
        rules = [(LIST, [reply(err="502", rc=1), listing(run(1)), listing(run(1))])]
        result, verdict = self.watch(rules)
        self.assertEqual(verdict, "green https://gh/runs/1@1")

    def test_waits_for_a_run_in_progress(self):
        rules = [(LIST, [listing(run(1, status="in_progress", conclusion=None))]),
                 ("run view 1", [view("in_progress", None), view()])]
        result, verdict = self.watch(rules)
        self.assertEqual(verdict, "green https://gh/runs/1@1")

    def test_a_failure_is_rerun_whole_and_commented_once(self):
        rules = [(LIST, [listing(run(1, conclusion="failure"))]),
                 ("run rerun 1", [reply()]),
                 ("pr comment 7", [reply()]),
                 ("run view 1", [view("completed", "failure", 1), view("in_progress", None, 2), view(attempt=2)])]
        result, verdict = self.watch(rules)
        self.assertEqual((result.returncode, verdict), (0, "green https://gh/runs/1@2"))
        self.assertEqual(self.calls("run", "rerun"), [["run", "rerun", "1"]])
        comment = self.calls("pr", "comment")
        self.assertEqual(len(comment), 1)
        body = comment[0][comment[0].index("--body") + 1]
        self.assertIn("attempt 2/3", body)
        self.assertIn("failure", body)
        self.assertNotIn("NEXT:", body)
        self.assertTrue(body.rstrip().endswith("-- deployer"))

    def test_the_cap_counts_the_runs_own_attempt(self):
        rules = [(LIST, [listing(run(1, conclusion="timed_out", attempt=3))])]
        result, verdict = self.watch(rules)
        self.assertEqual((result.returncode, verdict), (1, "red https://gh/runs/1 timed_out attempt=3 restarts=0"))
        self.assertEqual(self.calls("run", "rerun"), [])

    def test_restarts_stop_at_the_cap(self):
        rules = [(LIST, [listing(run(1, conclusion="failure"))]),
                 ("run rerun 1", [reply()]),
                 ("pr comment 7", [reply()]),
                 ("run view 1", [view("completed", "failure", 1), view("completed", "failure", 2)])]
        result, verdict = self.watch(rules, "--restarts", "1")
        self.assertEqual(verdict, "red https://gh/runs/1 failure attempt=2 restarts=1")
        self.assertEqual(len(self.calls("run", "rerun")), 1)

    def test_other_conclusions_are_never_restarted(self):
        rules = [(LIST, [listing(run(1, conclusion="cancelled"))])]
        result, verdict = self.watch(rules)
        self.assertEqual((result.returncode, verdict), (1, "red https://gh/runs/1 cancelled attempt=1 restarts=0"))

    def test_a_refused_rerun_is_red_and_consumes_nothing(self):
        rules = [(LIST, [listing(run(1, conclusion="failure"))]),
                 ("run rerun 1", [reply(err="run is too old to rerun", rc=1)])]
        result, verdict = self.watch(rules)
        self.assertEqual((result.returncode, verdict), (1, "red https://gh/runs/1 rerun-refused attempt=1 restarts=0"))
        self.assertIn("too old", result.stderr)
        self.assertEqual(self.calls("pr", "comment"), [])

    def test_a_run_that_never_finishes_times_out(self):
        rules = [(LIST, [listing(run(1, status="waiting", conclusion=None))]),
                 ("run view 1", [view("waiting", None)])]
        result, verdict = self.watch(rules, "--max-wait", "0")
        self.assertEqual((result.returncode, verdict), (1, "red https://gh/runs/1 timeout attempt=1 restarts=0"))

    def test_a_restart_that_never_finishes_times_out(self):
        rules = [(LIST, [listing(run(1, conclusion="failure"))]),
                 ("run rerun 1", [reply()]),
                 ("pr comment 7", [reply()]),
                 ("run view 1", [view("in_progress", None, 2)])]
        result, verdict = self.watch(rules, "--max-wait", "0")
        self.assertEqual((result.returncode, verdict), (1, "red https://gh/runs/1 timeout attempt=2 restarts=1"))

    def test_an_unreadable_view_is_a_retry(self):
        rules = [(LIST, [listing(run(1, status="in_progress", conclusion=None))]),
                 ("run view 1", [reply("not json"), view()])]
        result, verdict = self.watch(rules)
        self.assertEqual(verdict, "green https://gh/runs/1@1")

    def test_a_comment_that_fails_is_blocked(self):
        rules = [(LIST, [listing(run(1, conclusion="failure"))]),
                 ("run rerun 1", [reply()]),
                 ("pr comment 7", [reply(err="forbidden", rc=1)])]
        result, verdict = self.watch(rules)
        self.assertEqual((result.returncode, verdict), (3, "blocked comment-failed https://gh/runs/1"))


if __name__ == "__main__":
    unittest.main()
