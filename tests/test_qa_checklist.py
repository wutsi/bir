"""Tests for qa-checklist.py tick-covered: only covered AC items in the QA section are ticked, the edit is verified."""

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


class TickCoveredTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fake = Path(self.tmp.name) / "bin"

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, rules):
        env = fake_gh.install(self.fake, rules)
        return subprocess.run([sys.executable, str(SCRIPT), "tick-covered", "42"], env=env, capture_output=True,
                              text=True)

    def edits(self):
        return [call for call in fake_gh.calls(self.fake) if call[:2] == ["issue", "edit"]]

    def test_ticks_only_covered_ac_items_inside_the_qa_section(self):
        import importlib
        module = importlib.import_module("qa-checklist")
        self.assertEqual(module.tick_covered(BODY), (TICKED, ["AC2", "AC3"]))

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


if __name__ == "__main__":
    unittest.main()
