"""Tests for ship-state.py: one start point per state of a story, and what it reads from GitHub, git and the profile."""

import importlib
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
SCRIPT = BIR / "kit/scripts/ship-state.py"
sys.path.insert(0, str(BIR / "kit/scripts"))
ship = importlib.import_module("ship-state")

OPEN = {"number": 57, "state": "open", "merged_at": None, "body": "Refs #42"}
MERGED = {"number": 57, "state": "closed", "merged_at": "2026-01-01T00:00:00Z", "body": "Refs #42"}
CLOSED = {"number": 57, "state": "closed", "merged_at": None, "body": "Refs #42"}


def review(label, commit="head", at="2026-01-02T00:00:00Z"):
    return {"body": f"{label}: x", "commit_id": commit, "submitted_at": at}


def handoff(target, at="2026-01-03T00:00:00Z"):
    return {"next": target, "created_at": at}


class DecideTest(unittest.TestCase):
    def step(self, status, pr=None, **facts):
        base = {"status": status, "pr": pr, "prs": [pr] if pr else [], "open_children": False, "started": False,
                "pushed": False, "left_behind": False, "bug": False, "environment": True, "review": None, "handoff": None,
                "head": "head", "qa": {"word": "none", "manual": "1"}}
        return ship.decide({**base, **facts})[0]

    def test_no_pull_request(self):
        for status, facts, expected in (
            ("backlog", {}, "stop"), ("triaged", {}, "stop"), ("ready", {}, "implement"), ("in_progress", {}, "implement"),
            ("in_progress", {"started": True}, "implement"), ("review", {"pushed": True, "started": True}, "implement"),
            ("review", {"started": True}, "ask"), ("review", {}, "ask"), ("deploying", {}, "ask"), ("done", {}, "done"),
        ):
            with self.subTest(status=status, **facts):
                self.assertEqual(expected, self.step(status, **facts))

    def test_a_merged_pull_request(self):
        for status, expected in (("review", "merge"), ("deploying", "merge"), ("ready", "stop"), ("in_progress", "stop"),
                                 ("backlog", "stop"), ("done", "done")):
            with self.subTest(status=status):
                self.assertEqual(expected, self.step(status, MERGED))

    def test_a_pull_request_closed_without_a_merge_is_the_users_to_settle(self):
        self.assertEqual("ask", self.step("review", CLOSED))
        self.assertEqual("stop", self.step("backlog", CLOSED))

    def test_several_pull_requests_are_never_guessed(self):
        self.assertEqual("ask", self.step("review", OPEN, prs=[CLOSED, OPEN]))

    def test_an_open_pull_request_outside_review(self):
        self.assertEqual("implement", self.step("in_progress", OPEN))
        self.assertEqual("stop", self.step("in_progress", OPEN, review=review("Round 1 — Approved")))
        for status in ("ready", "deploying"):
            self.assertEqual("stop", self.step(status, OPEN))

    def test_the_latest_review_routes_a_story_in_review(self):
        for latest, note, expected in (
            (None, None, "review"),
            (review("Round 1 — Approved"), None, "merge"),
            (review("Final — Approved"), None, "merge"),
            (review("Round 2 — Changes requested (author)"), None, "implement"),
            (review("Final — Changes requested"), None, "stop"),
            (review("Round 1 — Approved", "old"), None, "review"),
            (review("Round 1 — Changes requested (author)", "old"), None, "review"),
            (review("Final — Changes requested", "old"), None, "review"),
            (review("Round 1 — Approved"), handoff("implement"), "implement"),
            (review("Round 1 — Approved", "old"), handoff("review"), "review"),
            (review("Round 1 — Approved", "old"), handoff("implement"), "review"),
            (review("Round 2 — Approved"), handoff("implement", "2026-01-01T00:00:00Z"), "merge"),
        ):
            with self.subTest(review=latest, handoff=note):
                self.assertEqual(expected, self.step("review", OPEN, review=latest, handoff=note))

    def test_an_epic_is_never_shipped_but_a_shipped_storys_bug_does_not_make_it_one(self):
        self.assertEqual("stop", self.step("ready", open_children=True))
        self.assertEqual("verify", self.step("in_testing", MERGED, open_children=True))
        self.assertEqual("done", self.step("done", open_children=True))

    def test_what_the_tester_has_left(self):
        for word, manual, bug, environment, expected in (
            ("none", "1", False, True, "verify"), ("pending", "1", False, True, "verify"),
            ("none", "1", False, False, "shipped"), ("none", "0", False, False, "verify"),
            ("none", "0", True, False, "shipped"), ("none", "unknown", False, False, "shipped"),
            ("ready", "1", False, False, "verify"), ("applied", "0", False, True, "shipped"),
        ):
            with self.subTest(word=word, manual=manual, bug=bug, environment=environment):
                self.assertEqual(expected, self.step("in_testing", MERGED, bug=bug, environment=environment,
                                                     qa={"word": word, "manual": manual}))

    def test_a_shipped_story_with_a_branch_left_goes_back_to_the_deployer(self):
        self.assertEqual("merge", self.step("in_testing", MERGED, left_behind=True, qa={}))


class ReadTest(unittest.TestCase):
    def test_a_branch_is_the_storys_by_the_profiles_pattern(self):
        for pattern in ("<type>/<story-id>-<scope>-<topic>", ""):
            for name, expected in (("feat/42-api-export", True), ("fix/42-x", True), ("feat/420-api", False),
                                   ("fix/910-http-42-error", False), ("groom/42-export", False), ("main", False)):
                with self.subTest(pattern=pattern, name=name):
                    self.assertEqual(expected, ship.story_branch(name, "42", pattern))
        self.assertTrue(ship.story_branch("team/story-42/x", "42", "team/story-<story-id>/<topic>"))

    def test_the_environments_the_tester_can_use(self):
        self.assertTrue(ship.has_environment({"environment.test.urls.app": "https://x"}))
        self.assertTrue(ship.has_environment({"environment.sandbox.mocked": "true"}))
        self.assertFalse(ship.has_environment({"environment.production.urls.app": "https://x", "environment.test.urls": ""}))

    def test_the_template_profile_is_read(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / ".agents/project-profile.yaml"
            target.parent.mkdir()
            target.write_text((BIR / "templates/project-profile.yaml").read_text())
            profile = ship.load_profile(Path(folder))
            self.assertIn("<id>", profile["repository.story_ref"])
            self.assertTrue(profile["tracker.statuses.in_testing"])
            target.write_text(target.read_text().replace("    in_testing:", "    elsewhere:"))
            with self.assertRaisesRegex(ship.ReadError, "tracker.statuses.in_testing"):
                ship.load_profile(Path(folder))


PROFILE = """platform: github
repository:
  default_branch: main
  story_ref: "Refs #<id>"
tracker:
  project: Board
  statuses: { backlog: B, triaged: T, ready: Ready, in_progress: Doing, review: In review, deploying: D, in_testing: In Testing, done: Done }
branch:
  pattern: "<type>/<story-id>-<topic>"
environment:
  sandbox:
    urls:
      app: http://localhost:1
"""
ISSUE = json.dumps({"labels": [], "total": 0, "completed": 0})


def lines(*rows):
    return "".join(json.dumps(row) + "\n" for row in rows)


class CommandTest(unittest.TestCase):
    """The whole script, against a real clone and a fake `gh`."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root, self.fake = Path(self.tmp.name) / "repo", Path(self.tmp.name) / "bin"
        self.git("init", "-q", "-b", "main", str(self.root), cwd=self.tmp.name)
        self.git("init", "-q", "--bare", str(Path(self.tmp.name) / "origin"), cwd=self.tmp.name)
        self.git("remote", "add", "origin", str(Path(self.tmp.name) / "origin"))
        self.git("-c", "user.name=x", "-c", "user.email=x@example.com", "commit", "-q", "--allow-empty", "-m", "x")
        (self.root / ".agents").mkdir()
        (self.root / ".agents/project-profile.yaml").write_text(PROFILE)

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args, cwd=None):
        subprocess.run(["git", *args], cwd=cwd or self.root, check=True, capture_output=True)

    def call(self, status, prs=(), rules=(), story="42"):
        board = {"project": {"title": "Board"}, "items": [{"id": "I", "status": status, "title": "t",
                                                           "content": {"number": 42, "type": "Issue"}}]}
        (self.root / ".git/agent-board.json").write_text(json.dumps(board))
        env = fake_gh.install(self.fake, [
            *rules, ("repo view", [reply("o/r\n")]), ("api repos/o/r/issues/42 --jq", [reply(ISSUE)]),
            ("api -X GET -f q=repo:o/r is:pr \"Refs #42\" in:body search/issues", [reply(lines(*prs))])])
        result = subprocess.run([sys.executable, str(SCRIPT), story], cwd=self.root, env=env, capture_output=True, text=True)
        return result.returncode, result.stdout.strip().splitlines()

    def test_a_first_run_then_a_resume(self):
        self.assertEqual((0, "step=implement story=42 pr=- first=yes status=Ready"), self.last(self.call("Ready", story="#42")))
        self.git("branch", "feat/42-export")
        self.assertEqual((0, "step=implement story=42 pr=- first=no status=Doing"), self.last(self.call("Doing")))

    @staticmethod
    def last(result):
        return result[0], result[1][-1]

    def test_a_branch_on_origin_alone_is_a_resume(self):
        self.git("push", "-q", "origin", "main:refs/heads/feat/42-export")
        self.assertEqual((0, "step=implement story=42 pr=- first=no status=In review"), self.last(self.call("In review")))

    def test_an_approved_head_and_a_longer_id_the_search_also_found(self):
        code, out = self.call("In review", [{**OPEN, "number": 9, "body": "Refs #420"}, OPEN], [
            ("api repos/o/r/pulls/57 --jq", [reply(lines({"sha": "head"}))]),
            ("api --paginate repos/o/r/pulls/57/reviews", [reply(lines(
                review("Round 1 — Changes requested (author)", "old"), review("Round 2 — Approved"),
                {**review("x"), "body": ""}, {**review("x"), "body": "Looks good — Approved"}))]),
            ("api --paginate repos/o/r/issues/57/comments", [reply(lines({"body": None, "created_at": "z"}))])])
        self.assertEqual((0, "step=merge story=42 pr=57 first=no status=In review"), (code, out[-1]))
        self.assertEqual("why: the latest review approves the head", out[0])

    def test_only_the_deployers_comment_hands_off(self):
        comments = [{"body": "NEXT: implement 42", "created_at": "2026-01-09T00:00:00Z"},
                    {"body": "a.txt\nNEXT: implement 42\n<!-- ai-agent: deployer; x -->", "created_at": "2026-01-03T00:00:00Z"}]
        for rows, expected in ((comments[:1], "merge"), (comments, "implement")):
            with self.subTest(comments=len(rows)):
                _, out = self.call("In review", [OPEN], [
                    ("api repos/o/r/pulls/57 --jq", [reply(lines({"sha": "head"}))]),
                    ("api --paginate repos/o/r/pulls/57/reviews", [reply(lines(review("Round 1 — Approved")))]),
                    ("api --paginate repos/o/r/issues/57/comments", [reply(lines(*rows))])])
                self.assertTrue(out[-1].startswith(f"step={expected} "), out)

    def test_a_story_in_testing(self):
        rules = [("api repos/o/r/pulls/57 --jq", [reply(lines({"ref": "feat/42-export"}))]),
                 ("api repos/{owner}/{repo}/issues/42/comments", [reply("")]),
                 ("api repos/{owner}/{repo}/issues/42 --jq .body", [reply("## QA\n\n- [ ] AC1 — Pay (manual)\n")])]
        prs = [MERGED, {**CLOSED, "number": 60}]
        self.assertEqual((0, "step=verify story=42 pr=57 first=no status=In Testing"), self.last(self.call("In Testing", prs, rules)))
        self.git("branch", "feat/42-export")
        self.assertEqual((0, "step=merge story=42 pr=57 first=no status=In Testing"), self.last(self.call("In Testing", prs, rules)))

    def test_a_failed_read_names_no_step(self):
        code, out = self.call("In review", [OPEN], [("api repos/o/r/pulls/57 --jq", [reply(err="boom", rc=1)])])
        self.assertEqual((1, "step=unknown story=42"), (code, out[-1]))
        self.assertIn("boom", out[0])
        self.assertEqual((1, "step=unknown story=42"), self.last(self.call("Someday")))

    def test_it_writes_nothing_to_github(self):
        self.call("Ready")
        for call in fake_gh.calls(self.fake):
            self.assertIn(call[0], ("api", "repo"))
            self.assertFalse({"POST", "PATCH", "DELETE"} & set(call), call)

    def test_usage(self):
        self.assertEqual(2, subprocess.run([sys.executable, str(SCRIPT), "PRD-1"], capture_output=True).returncode)


if __name__ == "__main__":
    unittest.main()
