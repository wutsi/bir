"""Tests for sprint-log.sh: the key="value" line, the escaping, the closed event set and the append-only file."""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path

BIR = Path(__file__).resolve().parents[1]
SCRIPT = BIR / "kit/scripts/sprint-log.sh"
STAMP = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z"


class SprintLogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.sprint = Path(self.tmp.name) / "2026-12-19-sprint"
        self.sprint.mkdir()
        self.log = self.sprint / "events.log"

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, *args):
        return subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True)

    def lines(self):
        return self.log.read_text().splitlines()

    def test_appends_one_stamped_line(self):
        result = self.call(str(self.sprint), "phase.start", "#42", "agent=reviewer", "round=1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(self.lines()[0], rf'^{STAMP} event="phase\.start" story="42" agent="reviewer" round="1"$')

    def test_run_level_event_takes_a_dash(self):
        self.assertEqual(self.call(str(self.sprint), "run.start", "-", "lanes=4").returncode, 0)
        self.assertRegex(self.lines()[0], rf'^{STAMP} event="run\.start" lanes="4"$')

    def test_appends_never_rewrites(self):
        self.call(str(self.sprint), "run.start", "-")
        self.call(str(self.sprint), "run.end", "-")
        self.assertEqual([line.split()[1] for line in self.lines()], ['event="run.start"', 'event="run.end"'])

    def test_escapes_quotes_backslashes_and_line_breaks(self):
        self.call(str(self.sprint), "phase.end", "#7", "next=implement 7", 'reason=say "hi"\nnow\tC:\\x',
                  "empty=", "eq=a=b")
        self.assertEqual(len(self.lines()), 1)
        line = self.lines()[0]
        self.assertTrue(line.endswith(r'next="implement 7" reason="say \"hi\"\nnow\tC:\\x" empty="" eq="a=b"'), line)

    def test_a_line_parses_back_to_its_values(self):
        value = 'a "b" \\ c\nd'
        self.call(str(self.sprint), "gate.open", "#3", f"note={value}")
        fields = dict(re.findall(r'([a-z_]+)="((?:[^"\\]|\\.)*)"', self.lines()[0]))
        unescape = {"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\"}
        decoded = re.sub(r"\\(.)", lambda m: unescape[m.group(1)], fields["note"])
        self.assertEqual(decoded, value)
        self.assertEqual((fields["event"], fields["story"]), ("gate.open", "3"))

    def test_several_events_are_written_together_or_not_at_all(self):
        self.assertEqual(self.call(str(self.sprint), "run.start", "-", "lanes=4", "--", "lane.assign", "#4", "lane=A").returncode, 0)
        self.assertEqual([line.split(" ", 1)[1] for line in self.lines()],
                         ['event="run.start" lanes="4"', 'event="lane.assign" story="4" lane="A"'])
        self.assertNotEqual(self.call(str(self.sprint), "run.end", "-", "--", "nope", "-").returncode, 0)
        self.assertEqual(len(self.lines()), 2)

    def test_rejects_the_reserved_keys(self):
        for pair in ("event=x", "story=1"):
            with self.subTest(pair=pair):
                self.assertNotEqual(self.call(str(self.sprint), "run.start", "-", pair).returncode, 0)

    def test_rejects_an_unknown_event(self):
        result = self.call(str(self.sprint), "phase.begin", "#7")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unknown event", result.stderr)
        self.assertFalse(self.log.exists())

    def test_rejects_a_bare_story_number(self):
        self.assertNotEqual(self.call(str(self.sprint), "story.shipped", "42").returncode, 0)

    def test_rejects_a_malformed_pair(self):
        for pair in ("Agent=x", "agent", "=x"):
            with self.subTest(pair=pair):
                self.assertNotEqual(self.call(str(self.sprint), "story.shipped", "#1", pair).returncode, 0)

    def test_rejects_a_missing_sprint_folder(self):
        result = self.call(str(Path(self.tmp.name) / "2026-12-20-other"), "run.start", "-")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no such sprint folder", result.stderr)

    def test_path(self):
        result = self.call("path", str(self.sprint))
        self.assertEqual(result.stdout.strip(), str(self.log))

    def test_every_event_in_the_playbook_is_known(self):
        skill = (BIR / "kit/playbooks/ship-sprint/events-log.md").read_text()
        table = re.findall(r"^\| `([a-z]+\.[a-z]+)` \|", skill, flags=re.M)
        self.assertGreaterEqual(len(table), 18)
        script = SCRIPT.read_text()
        for event in table:
            with self.subTest(event=event):
                self.assertIn(f" {event} ", script.replace("\n", " "))
        events = re.search(r'EVENTS="([^"]+)"', script).group(1).split()
        self.assertEqual(sorted(events), sorted(table))


if __name__ == "__main__":
    unittest.main()
