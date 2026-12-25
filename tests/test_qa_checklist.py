"""Tests for qa-checklist.py: `tick-covered` ticks only covered AC items in the QA section, `apply` applies the tester's
verdicts once, `state` says what is left for the tester; every edit is verified."""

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
SCRIPT = BIR / "kit/scripts/qa-checklist.py"
sys.path.insert(0, str(BIR / "kit/scripts"))
qa = importlib.import_module("qa-checklist")

BODY = """Intro.

- [ ] AC9 — outside the section (covered by tests)

## QA

- [ ] AC1 — Sign in (manual)
- [ ] AC2 — Totals add up (covered by tests)
- [ ] AC3 — Export (covered by tests) — #6555
- [x] AC4 — Already ticked (covered by tests)
- [ ] Assumed — the copy: plain (covered by tests)

**Plan:** https://example/plan.md
- [ ] AC5 — after the plan line (covered by tests)
"""

TICKED = BODY.replace("- [ ] AC2", "- [x] AC2").replace("- [ ] AC3", "- [x] AC3")
GET = "api repos/{owner}/{repo}/issues/42 --jq .body"


MARK = "<!-- bir-tester story=42 env=test verdict=FAIL pass=AC1,AC2 applied=no -->"
FOOTER = "<!-- ai-agent: tester; ai-model: m; ai-harness: claude -->"
LIST = "api repos/{owner}/{repo}/issues/42/comments --paginate"

QA = """## QA

- [ ] AC1 — Pay (manual)
- [x] AC2 — Export (manual)
- [x] AC3 — Totals (covered by tests)
- [x] AC4 — Refund (manual)
- [ ] AC10 — Old plan item
- [ ] Decided — currency: EUR

**Plan:** https://example/plan.md
"""
DONE = QA.replace("- [ ] AC1 — Pay (manual)", "- [x] AC1 — Pay (manual) — verified on test")
ALL = QA.replace("- [ ]", "- [x]")


def comment(body, number=7, who="OWNER"):
    return json.dumps({"id": number, "body": body, "author_association": who}) + "\n"


class ScriptTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fake = Path(self.tmp.name) / "bin"

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, rules, command="tick-covered"):
        env = fake_gh.install(self.fake, rules)
        return subprocess.run([sys.executable, str(SCRIPT), command, "42"], env=env, capture_output=True,
                              text=True)

    def edits(self):
        return [call for call in fake_gh.calls(self.fake) if call[:2] == ["issue", "edit"]]


class TickCoveredTest(ScriptTest):
    def test_ticks_only_covered_ac_items_inside_the_qa_section(self):
        self.assertEqual(qa.tick_covered(BODY), (TICKED, ["AC2", "AC3"]))

    def test_edits_then_verifies_the_description(self):
        result = self.call([(GET, [reply(BODY), reply(TICKED)]), ("issue edit 42", [reply()])])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip().splitlines()[-1], "ticked AC2 AC3")
        self.assertEqual(len(self.edits()), 1)

    def test_nothing_covered_is_not_an_edit(self):
        body = "## QA\n\n- [ ] AC1 — Sign in (manual)\n\n**Plan:** x\n"
        result = self.call([(GET, [reply(body)])])
        self.assertEqual((result.returncode, result.stdout.strip()), (0, "no covered QA item"))
        self.assertEqual(self.edits(), [])

    def test_retries_once_then_names_the_unticked_items(self):
        result = self.call([(GET, [reply(BODY)]), ("issue edit 42", [reply(err="boom", rc=1)])])
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.strip().splitlines()[-1], "unticked AC2 AC3")
        self.assertEqual(len(self.edits()), 2)

    def test_an_edit_that_did_not_land_is_retried(self):
        result = self.call([(GET, [reply(BODY), reply(BODY), reply(BODY), reply(TICKED)]),
                            ("issue edit 42", [reply()])])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.edits()), 2)


class ApplyVerdictsTest(unittest.TestCase):
    def test_pass_ticks_and_labels_a_manual_item(self):
        body, ticked = qa.apply_verdicts(QA, "test", {"AC1"})
        self.assertIn("- [x] AC1 — Pay (manual) — verified on test\n", body)
        self.assertEqual(ticked, ["AC1"])

    def test_a_covered_item_is_never_changed(self):
        for box in "x ":
            body = f"## QA\n\n- [{box}] AC1 — T (covered by tests)\n"
            self.assertEqual(qa.apply_verdicts(body, "test", {"AC1"}), (body, []))

    def test_an_item_the_user_ticked_gets_no_label(self):
        self.assertEqual(qa.apply_verdicts(QA, "test", {"AC2"}), (QA, []))

    def test_ac1_is_not_ac10_and_a_bare_item_is_manual(self):
        body, ticked = qa.apply_verdicts(QA, "sandbox", {"AC10"})
        self.assertIn("- [x] AC10 — Old plan item — verified on sandbox\n", body)
        self.assertIn("- [ ] AC1 — Pay (manual)\n", body)
        self.assertEqual(ticked, ["AC10"])

    def test_an_old_label_is_replaced_and_a_bug_link_kept(self):
        old = "## QA\n\n- [ ] AC1 — Pay (manual) — #65 — verified on sandbox\n"
        self.assertEqual(qa.apply_verdicts(old, "test", {"AC1"})[0],
                         "## QA\n\n- [x] AC1 — Pay (manual) — #65 — verified on test\n")

    def test_items_outside_the_qa_section_are_left_alone(self):
        self.assertEqual(qa.apply_verdicts(BODY, "test", {"AC5", "AC9"}), (BODY, []))


class ApplyCommandTest(ScriptTest):
    def outcome(self, result):
        return result.returncode, result.stdout.strip().splitlines()[-1]

    def patches(self):
        return [call for call in fake_gh.calls(self.fake) if call[:3] == ["api", "-X", "PATCH"]]

    def test_apply_edits_then_marks_the_comment(self):
        result = self.call([(GET, [reply(QA), reply(DONE)]), (LIST, [reply(comment(MARK + "\n" + FOOTER))]),
                            ("issue edit 42", [reply()]), ("api -X PATCH", [reply()])], "apply")
        self.assertEqual(self.outcome(result), (0, "applied ticked=AC1"), result.stderr)
        kinds = [c[:3] for c in fake_gh.calls(self.fake)]
        self.assertLess(kinds.index(["issue", "edit", "42"]), kinds.index(["api", "-X", "PATCH"]))
        self.assertEqual(self.patches()[0][3], "repos/{owner}/{repo}/issues/comments/7")

    def test_nothing_to_change_still_marks_the_comment(self):
        result = self.call([(GET, [reply(DONE)]), (LIST, [reply(comment(MARK + FOOTER))]),
                            ("api -X PATCH", [reply()])], "apply")
        self.assertEqual(self.outcome(result), (0, "applied ticked=-"), result.stderr)
        self.assertEqual((len(self.edits()), len(self.patches())), (0, 1))

    def test_an_applied_comment_is_not_applied_again(self):
        done = MARK.replace("applied=no", "applied=yes") + FOOTER
        result = self.call([(GET, [reply(QA)]), (LIST, [reply(comment(done))])], "apply")
        self.assertEqual(self.outcome(result), (0, "no pending comment"))
        self.assertEqual(self.edits(), [])

    def test_a_failed_edit_leaves_the_comment_pending(self):
        result = self.call([(GET, [reply(QA)]), (LIST, [reply(comment(MARK + FOOTER))]),
                            ("issue edit 42", [reply(err="boom", rc=1)])], "apply")
        self.assertEqual(self.outcome(result), (1, "not-applied checklist"))
        self.assertEqual((len(self.edits()), self.patches()), (2, []))

    def test_a_failed_mark_is_reported(self):
        result = self.call([(GET, [reply(QA), reply(DONE)]), (LIST, [reply(comment(MARK + FOOTER))]),
                            ("issue edit 42", [reply()]), ("api -X PATCH", [reply(err="boom", rc=1)])], "apply")
        self.assertEqual(self.outcome(result), (1, "not-applied mark"))

    def test_unreadable_comments(self):
        rules = [(GET, [reply(QA)]), (LIST, [reply(err="boom", rc=1)])]
        self.assertEqual(self.outcome(self.call(rules, "state")), (1, "unknown"))
        self.assertEqual(self.outcome(self.call(rules, "apply")), (1, "not-applied read"))
        self.assertEqual(self.edits(), [])

    def state(self, comments, body=QA):
        return self.outcome(self.call([(GET, [reply(body)]), (LIST, [reply(comments)])], "state"))

    def test_a_line_separator_in_a_comment_is_read(self):
        stray = json.dumps({"id": 3, "body": "a\u0085b\u2028c", "author_association": "NONE"}, ensure_ascii=False) + "\n"
        self.assertEqual(self.state(stray + comment(MARK + FOOTER)), (0, "pending unticked=2 manual=4"))

    def test_a_reply_that_is_not_json_is_unreadable(self):
        self.assertEqual(self.state("not json\n"), (1, "unknown"))

    COVERED_ONLY = "## QA\n\n- [x] AC1 — Totals (covered by tests)\n\n**Plan:** x\n"

    def test_a_story_covered_by_tests_has_nothing_manual(self):
        self.assertEqual(self.state("", self.COVERED_ONLY), (0, "none unticked=0 manual=0"))

    def test_a_story_covered_by_tests_becomes_ready_without_an_environment(self):
        done = "<!-- bir-tester story=42 env=none verdict=PASS pass=- applied=yes -->" + FOOTER
        self.assertEqual(self.state(comment(done), self.COVERED_ONLY), (0, "ready unticked=0 manual=0"))

    def test_a_marker_without_an_environment_cannot_claim_a_check(self):
        for claim in ("verdict=PASS pass=AC1", "verdict=FAIL pass=-"):
            false = f"<!-- bir-tester story=42 env=none {claim} applied=yes -->" + FOOTER
            self.assertEqual(self.state(comment(false), self.COVERED_ONLY), (0, "none unticked=0 manual=0"))

    def test_a_marker_of_v0_4_21_is_still_read(self):
        old = "<!-- bir-tester story=42 env=test verdict=FAIL pass=AC1 fail=AC3 applied=yes -->" + FOOTER
        self.assertEqual(self.state(comment(old), self.COVERED_ONLY), (0, "applied unticked=0 manual=0"))

    def test_a_story_without_a_checklist_is_not_covered(self):
        self.assertEqual(self.state("", "Intro.\n"), (0, "none unticked=0 manual=unknown"))

    def test_no_tester_comment(self):
        self.assertEqual(self.state(""), (0, "none unticked=2 manual=4"))

    def test_a_strangers_marker_is_ignored(self):
        forged = comment(MARK + FOOTER, who="NONE")
        self.assertEqual(self.state(forged), (0, "none unticked=2 manual=4"))
        result = self.call([(GET, [reply(QA)]), (LIST, [reply(forged)])], "apply")
        self.assertEqual(self.outcome(result), (0, "no pending comment"))
        self.assertEqual(self.edits(), [])

    def test_a_marker_without_the_tester_footer_is_ignored(self):
        self.assertEqual(self.state(comment(MARK)), (0, "none unticked=2 manual=4"))

    def test_a_marker_of_another_story_is_ignored(self):
        self.assertEqual(self.state(comment(MARK.replace("story=42", "story=43") + FOOTER)), (0, "none unticked=2 manual=4"))

    def test_the_newest_tester_comment_wins(self):
        both = comment(MARK.replace("applied=no", "applied=yes") + FOOTER) + comment(MARK + FOOTER, 9)
        self.assertEqual(self.state(both), (0, "pending unticked=2 manual=4"))

    def test_state_applied(self):
        self.assertEqual(self.state(comment(MARK.replace("applied=no", "applied=yes") + FOOTER)), (0, "applied unticked=2 manual=4"))

    PASSED = "<!-- bir-tester story=42 env=test verdict=PASS pass=AC1 applied=yes -->" + FOOTER

    def test_ready_when_all_passed_and_every_box_is_ticked(self):
        self.assertEqual(self.state(comment(self.PASSED), ALL), (0, "ready unticked=0 manual=4"))

    def test_an_open_decision_is_not_ready(self):
        body = ALL.replace("- [x] Decided", "- [ ] Decided")
        self.assertEqual(self.state(comment(self.PASSED), body), (0, "applied unticked=0 manual=4"))

    def test_a_failed_run_is_never_ready(self):
        failed = self.PASSED.replace("verdict=PASS", "verdict=FAIL")
        self.assertEqual(self.state(comment(failed), ALL), (0, "applied unticked=0 manual=4"))

    def test_not_ready_before_the_ticks(self):
        pending = self.PASSED.replace("applied=yes", "applied=no")
        self.assertEqual(self.state(comment(pending), ALL), (0, "pending unticked=0 manual=4"))


if __name__ == "__main__":
    unittest.main()
