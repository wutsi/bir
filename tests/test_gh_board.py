"""Tests for gh-board.sh set-status: one board write by status name, the cache cleared, distinct exits for each stop."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fake_gh  # noqa: E402

BIR = Path(__file__).resolve().parents[1]
SCRIPT = BIR / "kit/scripts/gh-board.sh"

BOARD = {
    "taken_at": "2026-12-21T00:00:00Z",
    "owner": "acme",
    "project": {"id": "PVT_1", "number": 3, "title": "Roadmap"},
    "status_field": {"id": "FIELD_1", "name": "Status",
                     "options": [{"id": "OPT_REVIEW", "name": "In review"},
                                 {"id": "OPT_DEPLOY", "name": "Deploying"}]},
    "items": [{"id": "ITEM_42", "status": "In review", "title": "Story", "content": {"number": 42, "type": "Issue"}}],
}


class BoardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        self.cache = self.repo / ".git/agent-board.json"
        self.fake = Path(self.tmp.name) / "bin"

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, rules, *args, env_extra=None):
        env = fake_gh.install(self.fake, rules)
        env.update(env_extra or {})
        return subprocess.run(["bash", str(SCRIPT), *args], cwd=self.repo, env=env, capture_output=True, text=True)

    def write_board(self, board=None):
        self.cache.write_text(json.dumps(board or BOARD))

    def edits(self):
        return [call for call in fake_gh.calls(self.fake) if call[:2] == ["project", "item-edit"]]


class SetStatusTest(BoardTest):
    def test_moves_the_card_by_status_name_and_clears_the_cache(self):
        self.write_board()
        result = self.run_script([("project item-edit", [fake_gh.reply()])], "set-status", "42", "Deploying")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.edits(), [["project", "item-edit", "--project-id", "PVT_1", "--id", "ITEM_42",
                                         "--field-id", "FIELD_1", "--single-select-option-id", "OPT_DEPLOY"]])
        self.assertFalse(self.cache.exists())

    def test_a_second_write_reuses_the_ids_without_a_snapshot(self):
        board = {**BOARD, "items": BOARD["items"] + [
            {"id": "ITEM_7", "status": "Ready", "title": "Epic", "content": {"number": 7, "type": "Issue"}}]}
        self.write_board(board)
        (self.repo / ".git/agent-board.ids.json").write_text(json.dumps(board))
        rules = [("project item-edit", [fake_gh.reply()])]
        self.assertEqual(self.run_script(rules, "set-status", "42", "Deploying").returncode, 0)
        result = self.run_script(rules, "set-status", "7", "In review")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([call[5] for call in self.edits()], ["ITEM_42", "ITEM_7"])
        self.assertFalse(self.cache.exists())

    def test_a_snapshot_keeps_its_ids(self):
        board = {"projects": [{"number": 3, "title": "Roadmap", "id": "PVT_1", "owner": {"login": "acme"}}]}
        items = {"items": [{"id": "ITEM_42", "status": "In review", "title": "Story",
                            "content": {"number": 42, "type": "Issue"}}]}
        rules = [
            ("repo view", [fake_gh.reply("acme\n")]),
            ("project list", [fake_gh.reply(json.dumps(board))]),
            ("project field-list", [fake_gh.reply(json.dumps({"fields": [BOARD["status_field"]]}))]),
            ("project item-list", [fake_gh.reply(json.dumps(items))]),
        ]
        self.assertEqual(self.run_script(rules, "snapshot", "Roadmap").returncode, 0)
        self.assertTrue((self.repo / ".git/agent-board.ids.json").exists())
        self.assertEqual(self.run_script([], "clear").returncode, 0)
        self.assertFalse(self.cache.exists())
        self.assertTrue((self.repo / ".git/agent-board.ids.json").exists())

    def test_a_card_already_there_is_not_written(self):
        self.write_board()
        result = self.run_script([], "set-status", "42", "In review")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.edits(), [])
        self.assertIn("unchanged", result.stdout)

    def test_a_status_the_board_lacks_exits_4(self):
        self.write_board()
        result = self.run_script([], "set-status", "42", "Shipped")
        self.assertEqual(result.returncode, 4)
        self.assertIn("Shipped", result.stderr)
        self.assertEqual(self.edits(), [])

    def test_no_snapshot_is_a_stop(self):
        result = self.run_script([], "set-status", "42", "Deploying")
        self.assertEqual(result.returncode, 1)
        self.assertIn("snapshot", result.stderr)

    def test_a_missing_story_refreshes_once_then_exits_3(self):
        self.write_board({**BOARD, "items": []})
        refreshed = {"projects": [{"number": 3, "title": "Roadmap", "id": "PVT_1", "owner": {"login": "acme"}}]}
        rules = [
            ("repo view", [fake_gh.reply("acme\n")]),
            ("project list", [fake_gh.reply(json.dumps(refreshed))]),
            ("project field-list", [fake_gh.reply(json.dumps({"fields": [BOARD["status_field"]]}))]),
            ("project item-list", [fake_gh.reply(json.dumps({"items": []}))]),
        ]
        result = self.run_script(rules, "set-status", "42", "Deploying")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertEqual(sum(call[:2] == ["project", "item-list"] for call in fake_gh.calls(self.fake)), 1)
        self.assertEqual(self.edits(), [])

    def test_a_rate_limit_waits_once_and_retries_once(self):
        self.write_board()
        limited = fake_gh.reply(err="GraphQL: API rate limit exceeded", rc=1)
        rules = [("project item-edit", [limited, fake_gh.reply()]), ("api rate_limit", [fake_gh.reply("0\n")])]
        result = self.run_script(rules, "set-status", "42", "Deploying")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.edits()), 2)

    def test_a_second_rate_limit_exits_5(self):
        self.write_board()
        limited = fake_gh.reply(err="GraphQL: API rate limit exceeded", rc=1)
        rules = [("project item-edit", [limited]), ("api rate_limit", [fake_gh.reply("0\n")])]
        result = self.run_script(rules, "set-status", "42", "Deploying")
        self.assertEqual(result.returncode, 5)
        self.assertEqual(len(self.edits()), 2)
        self.assertTrue(self.cache.exists())

    def test_any_other_failure_is_not_retried(self):
        self.write_board()
        rules = [("project item-edit", [fake_gh.reply(err="permission denied", rc=1)])]
        result = self.run_script(rules, "set-status", "42", "Deploying")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(self.edits()), 1)
        self.assertIn("permission denied", result.stderr)


class AddTest(BoardTest):
    """gh-board.sh add: the one way onto the board (GHB-1), its card id kept for the set-status after it."""

    RULES = [("repo view", [fake_gh.reply("https://github.com/acme/app\n")])]

    def adds(self):
        return [call for call in fake_gh.calls(self.fake) if call[:2] == ["project", "item-add"]]

    def test_adds_the_issue_then_a_set_status_needs_no_snapshot(self):
        self.write_board()
        rules = self.RULES + [("project item-add", [fake_gh.reply('{"id": "ITEM_51"}')]),
                              ("project item-edit", [fake_gh.reply()])]
        result = self.run_script(rules, "add", "51")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.adds(), [["project", "item-add", "3", "--owner", "acme",
                                        "--url", "https://github.com/acme/app/issues/51", "--format", "json"]])
        self.assertFalse(self.cache.exists())
        result = self.run_script(rules, "set-status", "51", "Deploying")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.edits()[-1][5], "ITEM_51")
        self.assertFalse([c for c in fake_gh.calls(self.fake) if c[:2] == ["project", "item-list"]])

    def test_no_snapshot_is_a_stop(self):
        result = self.run_script(self.RULES, "add", "51")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no board snapshot", result.stderr)

    def test_a_second_rate_limit_exits_5(self):
        self.write_board()
        limited = fake_gh.reply(err="API rate limit exceeded", rc=1)
        rules = self.RULES + [("project item-add", [limited]), ("api rate_limit", [fake_gh.reply("0\n")])]
        result = self.run_script(rules, "add", "51")
        self.assertEqual(result.returncode, 5)
        self.assertEqual(len(self.adds()), 2)


if __name__ == "__main__":
    unittest.main()
