"""Tests for sprint-retro.py: reading a sprint's events log and counting where the time went."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIR = Path(__file__).resolve().parents[1]
SCRIPT = BIR / "kit/scripts/sprint-retro.py"
_spec = importlib.util.spec_from_file_location("sprint_retro", SCRIPT)
retro = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(retro)

# One sprint, two lanes. #1 ships after a review round, a plan gate and a mechanical conflict; #2 waits on a lock,
# then is dropped; #3 is skipped. The run stops for an hour on #1's gate and resumes. The first review finds three
# blocking findings; the developer reports friction and a departure from the plan, #2's developer an environment fault.
LOG = """\
2026-12-19T10:00:00Z event="run.start" lanes="2" cap="4" queued="2"
2026-12-19T10:00:00Z event="story.queued" story="1" position="1" reason="P0"
2026-12-19T10:00:00Z event="story.queued" story="2" position="2" reason="P1"
2026-12-19T10:00:00Z event="story.skipped" story="3" reason="epic"
2026-12-19T10:00:00Z event="lane.assign" story="1" lane="A" locks="db"
2026-12-19T10:00:00Z event="story.wait" story="2" on="lock:db"
2026-12-19T10:00:00Z event="phase.start" story="1" agent="developer" session="d1" phase="implement" lane="A"
2026-12-19T10:30:00Z event="phase.end" story="1" agent="developer" session="d1" outcome="done" next="review 11" pr="11"
2026-12-19T10:30:00Z event="phase.start" story="1" agent="reviewer" session="r1" phase="review" lane="A" round="1" pr="11"
2026-12-19T10:40:00Z event="phase.end" story="1" agent="reviewer" session="r1" outcome="handoff" next="implement 1" findings="testing:2,quality:1"
2026-12-19T10:40:00Z event="phase.start" story="1" agent="developer" session="d1" phase="implement" lane="A" resume="yes"
2026-12-19T10:50:00Z event="phase.end" story="1" agent="developer" session="d1" outcome="gate" gate="plan"
2026-12-19T10:50:00Z event="gate.open" story="1" agent="developer" session="d1" type="plan"
2026-12-19T10:50:00Z event="lane.free" story="1" lane="A" reason="gated"
2026-12-19T10:50:00Z event="run.stop" reason="gate on #1"
2026-12-19T11:50:00Z event="run.resume" running="0" gated="1" merges="0"
2026-12-19T11:50:00Z event="gate.answer" story="1" decision="revise"
2026-12-19T11:50:00Z event="phase.start" story="1" agent="analyst" session="a1" phase="revise"
2026-12-19T12:00:00Z event="phase.end" story="1" agent="analyst" session="a1" outcome="done" next="none"
2026-12-19T12:00:00Z event="lane.assign" story="1" lane="A" locks="db"
2026-12-19T12:00:00Z event="phase.start" story="1" agent="developer" session="d1" phase="implement" lane="A" resume="yes"
2026-12-19T12:10:00Z event="phase.end" story="1" agent="developer" session="d1" outcome="done" next="review 11"
2026-12-19T12:10:00Z event="phase.note" story="1" agent="developer" session="d1" kind="repo" text="OrderTest is flaky, reran 3x"
2026-12-19T12:10:00Z event="phase.note" story="1" agent="developer" session="d1" kind="off-plan" text="step 4: kept the old endpoint"
2026-12-19T12:10:00Z event="phase.start" story="1" agent="reviewer" session="r2" phase="review" lane="A" round="2" pr="11"
2026-12-19T12:20:00Z event="phase.end" story="1" agent="reviewer" session="r2" outcome="done" approval="yes" next="merge 11"
2026-12-19T12:20:00Z event="merge.staged" story="1" pr="11" position="1"
2026-12-19T12:20:00Z event="lane.free" story="1" lane="A" reason="staged"
2026-12-19T12:20:00Z event="lane.assign" story="2" lane="B" locks="db"
2026-12-19T12:20:00Z event="phase.start" story="2" agent="developer" session="d2" phase="implement" lane="B"
2026-12-19T12:30:00Z event="phase.start" story="1" agent="deployer" session="m1" phase="merge"
2026-12-19T12:35:00Z event="phase.end" story="1" agent="deployer" session="m1" outcome="handoff" next="review 11"
2026-12-19T12:35:00Z event="merge.handoff" story="1" pr="11" kind="mechanical" next="review 11"
2026-12-19T12:40:00Z event="phase.end" story="2" agent="developer" session="d2" outcome="blocked"
2026-12-19T12:40:00Z event="phase.note" story="2" agent="developer" session="d2" kind="env" text="test database down"
2026-12-19T12:40:00Z event="story.dropped" story="2" reason="missing API \\"v2\\"" blocked_by="-"
2026-12-19T12:40:00Z event="lane.free" story="2" lane="B" reason="dropped"
2026-12-19T12:40:00Z event="lane.assign" story="1" lane="A" locks="db"
2026-12-19T12:40:00Z event="phase.start" story="1" agent="reviewer" session="r3" phase="review" lane="A" round="3" pr="11"
2026-12-19T12:50:00Z event="phase.end" story="1" agent="reviewer" session="r3" outcome="done" approval="yes"
2026-12-19T12:50:00Z event="merge.staged" story="1" pr="11" position="1"
2026-12-19T12:50:00Z event="lane.free" story="1" lane="A" reason="staged"
2026-12-19T12:50:00Z event="phase.start" story="1" agent="deployer" session="m2" phase="merge"
2026-12-19T13:10:00Z event="phase.end" story="1" agent="deployer" session="m2" outcome="done" next="none"
2026-12-19T13:10:00Z event="story.shipped" story="1" pr="11" qa_left="2"
2026-12-19T13:10:00Z event="run.end" shipped="1" dropped="1" skipped="1" left="0"
"""


def story(metrics, number):
    return next(s for s in metrics["stories"] if s["id"] == number)


class ParseTest(unittest.TestCase):
    def test_a_line_is_its_time_and_its_fields(self):
        event = retro.parse_line('2026-12-19T10:00:00Z event="phase.start" story="42" agent="reviewer"')
        self.assertEqual("phase.start", event["event"])
        self.assertEqual("42", event["story"])
        self.assertEqual(retro.parse_time("2026-12-19T10:00:00Z"), event["at"])

    def test_values_are_unescaped(self):
        event = retro.parse_line(r'2026-12-19T10:00:00Z event="run.stop" reason="a \"b\" c\\d\ne"')
        self.assertEqual('a "b" c\\d\ne', event["reason"])

    def test_a_malformed_line_is_none(self):
        for line in ("", "not a line", '2026-12-19T10:00:00Z story="1"', "2026-12-19 event=\"x\""):
            with self.subTest(line=line):
                self.assertIsNone(retro.parse_line(line))


class EventsTest(unittest.TestCase):
    def test_the_events_are_sprint_log_s_closed_set(self):
        text = (BIR / "kit/scripts/sprint-log.sh").read_text()
        events = text.split('EVENTS="', 1)[1].split('"', 1)[0].split()
        self.assertEqual(set(events), retro.EVENTS)


class MetricsTest(unittest.TestCase):
    def setUp(self):
        events, self.bad = retro.read_log(LOG.splitlines())
        self.metrics = retro.metrics(events, "2026-12-19-sprint")

    def verified(self, fields):
        line = f'2026-12-19T13:20:00Z event="story.verified" story="1" env="test" {fields} qa_left="1"'
        events, bad = retro.read_log((LOG + line + "\n").splitlines())
        self.assertEqual([], bad)
        return retro.metrics(events, "2026-12-19-sprint")

    def test_a_verified_story_replaces_the_items_left(self):
        one = story(self.verified('pass="2" fail="1" not_verified="0"'), 1)
        self.assertEqual({"env": "test", "pass": 2, "fail": 1, "not_verified": 0}, one["verified"])
        self.assertEqual(("1", "shipped"), (one["qa_left"], one["outcome"]))
        self.assertEqual(story(self.metrics, 1)["lead_seconds"], one["lead_seconds"])

    def test_a_story_never_verified(self):
        one = story(self.metrics, 1)
        self.assertEqual((None, "2"), (one["verified"], one["qa_left"]))

    def test_a_verdict_count_that_is_not_a_number_is_an_anomaly(self):
        found = self.verified('pass="two" fail="1" not_verified="0"')
        self.assertEqual({"env": "test", "pass": 0, "fail": 1, "not_verified": 0}, story(found, 1)["verified"])
        self.assertIn("#1 story.verified: pass two is not a number", found["anomalies"])

    def test_the_run(self):
        run = self.metrics["run"]
        self.assertTrue(run["ended"])
        self.assertEqual(3 * 3600 + 600, run["wall_seconds"])
        self.assertEqual(3600, run["stopped_seconds"])
        self.assertEqual(2 * 3600 + 600, run["active_seconds"])
        self.assertEqual(2, run["lanes"])
        self.assertEqual([{"at": "2026-12-19T10:50:00Z", "reason": "gate on #1"}], run["stops"])
        self.assertEqual(1, run["resumes"])

    def test_counts(self):
        counts = self.metrics["counts"]
        self.assertEqual({"shipped": 1, "dropped": 1, "skipped": 1, "left": 0}, counts["stories"])
        self.assertEqual(1, counts["gates"])
        self.assertEqual(1, counts["revises"])
        self.assertEqual(1, counts["handoffs"])

    def test_a_shipped_story(self):
        one = story(self.metrics, 1)
        self.assertEqual("shipped", one["outcome"])
        self.assertEqual(3 * 3600 + 600, one["lead_seconds"])
        # developer 30 + 10 + 10, reviewer 10 + 10 + 10, analyst 10, deployer 5 + 20 minutes
        self.assertEqual({"developer": 3000, "reviewer": 1800, "analyst": 600, "deployer": 1500}, one["agent_seconds"])
        self.assertEqual(3, one["review_rounds"])
        self.assertEqual(1, one["revises"])
        self.assertEqual([{"type": "plan", "decision": "revise", "seconds": 3600}], one["gates"])
        self.assertEqual(["mechanical"], one["handoffs"])
        self.assertEqual(600, one["merge_queue_seconds"])  # staged 12:20, deployer 12:30; staged 12:50, deployer 12:50
        self.assertEqual("2", one["qa_left"])
        self.assertEqual(9, len(one["phases"]))
        self.assertEqual({"agent": "developer", "phase": "implement", "seconds": 600, "outcome": "gate",
                          "resume": True, "round": None}, {k: one["phases"][2][k] for k in
                                                           ("agent", "phase", "seconds", "outcome", "resume", "round")})

    def test_the_agents_notes_and_the_review_findings(self):
        one, two = story(self.metrics, 1), story(self.metrics, 2)
        self.assertEqual([{"agent": "developer", "kind": "repo", "text": "OrderTest is flaky, reran 3x"},
                          {"agent": "developer", "kind": "off-plan", "text": "step 4: kept the old endpoint"}],
                         one["notes"])
        self.assertEqual([{"agent": "developer", "kind": "env", "text": "test database down"}], two["notes"])
        self.assertEqual({"testing": 2, "quality": 1}, one["findings"])
        self.assertEqual({}, two["findings"])
        self.assertEqual({"env": 1, "off-plan": 1, "repo": 1}, self.metrics["counts"]["notes"])
        self.assertEqual({"quality": 1, "testing": 2}, self.metrics["counts"]["findings"])
        self.assertEqual({"testing": 2, "quality": 1}, one["phases"][1]["findings"])

    def test_a_dropped_story_and_its_wait(self):
        two = story(self.metrics, 2)
        self.assertEqual("dropped", two["outcome"])
        self.assertEqual('missing API "v2"', two["reason"])
        self.assertEqual(2 * 3600 + 1200, two["wait_seconds"])
        self.assertEqual(1200, two["lead_seconds"])

    def test_a_skipped_story(self):
        three = story(self.metrics, 3)
        self.assertEqual("skipped", three["outcome"])
        self.assertEqual("epic", three["reason"])
        self.assertIsNone(three["lead_seconds"])

    def test_where_the_time_went(self):
        time = self.metrics["time"]
        self.assertEqual({"developer": 4200, "reviewer": 1800, "analyst": 600, "deployer": 1500}, time["agent_seconds"])
        self.assertEqual(3600, time["gate_seconds"])
        self.assertEqual({"lock:db": 2 * 3600 + 1200}, time["wait_seconds"])
        self.assertEqual(600, time["merge_queue_seconds"])

    def test_lane_utilization_is_held_time_over_lanes_and_active_time(self):
        # lane A: 50 + 20 + 10 minutes; lane B: 20 minutes; over 2 lanes x 2h10m active (the hour stopped left out)
        self.assertAlmostEqual(6000 / (2 * 7800), self.metrics["run"]["lane_utilization"], places=3)

    def test_a_clean_log_has_no_anomaly(self):
        self.assertEqual([], self.bad)
        self.assertEqual([], self.metrics["anomalies"])


class PartialRunTest(unittest.TestCase):
    def test_an_unended_run_and_an_open_phase(self):
        lines = LOG.splitlines()[:9] + ["garbage"]
        events, bad = retro.read_log(lines)
        metrics = retro.metrics(events, "s")
        self.assertFalse(metrics["run"]["ended"])
        self.assertEqual("left", story(metrics, 1)["outcome"])
        self.assertEqual([10], bad)
        self.assertIn("#1 reviewer session r1 has no phase.end", metrics["anomalies"])

    def test_a_wake_up_resume_continues_the_open_phase(self):
        events, _ = retro.read_log([
            '2026-12-19T10:00:00Z event="run.start" lanes="1"',
            '2026-12-19T10:00:00Z event="story.queued" story="1"',
            '2026-12-19T10:00:00Z event="phase.start" story="1" agent="reviewer" session="r1" phase="review" lane="A"',
            '2026-12-19T10:30:00Z event="run.wakeup" recovered="1"',
            '2026-12-19T10:30:00Z event="phase.start" story="1" agent="reviewer" session="r1" phase="review" lane="A"'
            ' resume="yes"',
            '2026-12-19T10:40:00Z event="phase.end" story="1" agent="reviewer" session="r1" outcome="done"'])
        metrics = retro.metrics(events, "s")
        self.assertEqual([], [a for a in metrics["anomalies"] if "started twice" in a])
        self.assertEqual(2400, story(metrics, 1)["agent_seconds"]["reviewer"])

    def test_a_revision_resumed_after_its_prototype_counts_once(self):
        events, _ = retro.read_log([
            '2026-12-19T10:00:00Z event="run.start" lanes="1"',
            '2026-12-19T10:00:00Z event="story.queued" story="1"',
            '2026-12-19T10:00:00Z event="phase.start" story="1" agent="analyst" session="a1" phase="revise"',
            '2026-12-19T10:10:00Z event="phase.end" story="1" agent="analyst" session="a1" outcome="handoff"',
            '2026-12-19T10:10:00Z event="phase.start" story="1" agent="designer" session="g1" phase="prototype"',
            '2026-12-19T10:30:00Z event="phase.end" story="1" agent="designer" session="g1" outcome="gate"',
            '2026-12-19T10:40:00Z event="phase.start" story="1" agent="analyst" session="a1" phase="revise"'
            ' resume="yes"',
            '2026-12-19T10:50:00Z event="phase.end" story="1" agent="analyst" session="a1" outcome="done"'])
        one = story(retro.metrics(events, "s"), 1)
        self.assertEqual(1, one["revises"])
        self.assertEqual({"analyst": 1200, "designer": 1200}, one["agent_seconds"])

    def test_a_second_start_without_resume_is_an_anomaly(self):
        events, _ = retro.read_log([
            '2026-12-19T10:00:00Z event="run.start" lanes="1"',
            '2026-12-19T10:00:00Z event="story.queued" story="1"',
            '2026-12-19T10:00:00Z event="phase.start" story="1" agent="reviewer" session="r1" phase="review" lane="A"',
            '2026-12-19T10:30:00Z event="phase.start" story="1" agent="reviewer" session="r1" phase="review" lane="A"'])
        self.assertIn("#1 reviewer session r1 started twice without a phase.end",
                      retro.metrics(events, "s")["anomalies"])

    def test_an_unknown_event_is_an_anomaly(self):
        events, _ = retro.read_log(['2026-12-19T10:00:00Z event="run.start" lanes="1"',
                                    '2026-12-19T10:01:00Z event="story.teleport" story="1"'])
        self.assertIn("unknown event story.teleport at 2026-12-19T10:01:00Z", retro.metrics(events, "s")["anomalies"])

    def test_an_unknown_note_kind_or_finding_category_is_an_anomaly(self):
        events, _ = retro.read_log([
            '2026-12-19T10:00:00Z event="phase.start" story="1" agent="reviewer" session="r1"',
            '2026-12-19T10:10:00Z event="phase.end" story="1" agent="reviewer" session="r1" findings="testing:2,vibes:1,x"',
            '2026-12-19T10:10:00Z event="phase.note" story="1" agent="reviewer" session="r1" kind="mood" text="meh"'])
        metrics = retro.metrics(events, "s")
        self.assertEqual({"testing": 2}, story(metrics, 1)["findings"])
        self.assertEqual([], story(metrics, 1)["notes"])
        self.assertIn("#1 reviewer session r1: unknown finding category vibes", metrics["anomalies"])
        self.assertIn("#1 reviewer session r1: finding count x is not <category>:<n>", metrics["anomalies"])
        self.assertIn("#1 reviewer session r1: unknown note kind mood", metrics["anomalies"])


class CostTest(unittest.TestCase):
    """#1 ships after a resumed developer and a review; #2 is dropped; the `bir` agent is in no story."""

    @staticmethod
    def used(agent, session, cost, story=None, model="m1", out=1000):
        return ('2026-12-19T10:00:00Z event="llm.usage"' + (f' story="{story}"' if story else "")
                + f' agent="{agent}" session="{session}" model="{model}" tokens_in="1" tokens_out="{out}" cache_write="2" '
                f'cache_read="3" cost_usd="{cost}" source="estimated"')

    @staticmethod
    def phase(story, agent, session, *between, resume=""):
        start = f'2026-12-19T10:00:00Z event="phase.start" story="{story}" agent="{agent}" session="{session}" phase="p"{resume}'
        return [start, *between, f'2026-12-19T10:00:00Z event="phase.end" story="{story}" agent="{agent}" session="{session}"']

    def measure(self, reviewer):
        lines = [*self.phase(1, "developer", "d1"), self.used("developer", "d1", "1.5000", 1),
                 *self.phase(1, "developer", "d1", resume=' resume="yes"'), self.used("developer", "d1", "0.5000", 1),
                 *self.phase(1, "reviewer", "r1", self.used("reviewer", "r1", "0.1000", 1)), *reviewer,
                 '2026-12-19T10:00:00Z event="story.shipped" story="1" pr="11"',
                 *self.phase(2, "developer", "d2"), self.used("developer", "d2", "4.0000", 2),
                 '2026-12-19T10:00:00Z event="story.dropped" story="2" reason="x"',
                 self.used("bir", "main", "3.0000"), '2026-12-19T10:00:00Z event="run.end"']
        events, bad = retro.read_log(lines)
        self.assertEqual([], bad)
        return retro.metrics(events, "s")

    def test_the_cost_of_each_story_phase_and_agent(self):
        m = self.measure([self.used("reviewer", "r1", "0.2500", 1, model="m2")])
        self.assertEqual([], m["anomalies"])
        self.assertEqual((2.35, 4.0), (story(m, 1)["usage"]["cost_usd"], story(m, 2)["usage"]["cost_usd"]))
        self.assertEqual([1.5, 0.5, 0.35], [p["usage"]["cost_usd"] for p in story(m, 1)["phases"]])
        self.assertEqual({"bir": 3.0, "developer": 6.0, "reviewer": 0.35}, {a: u["cost_usd"] for a, u in m["cost"]["agents"].items()})
        self.assertEqual({"m1": 9.1, "m2": 0.25}, {name: u["cost_usd"] for name, u in m["cost"]["models"].items()})
        self.assertEqual((9.35, 6000), (m["cost"]["cost_usd"], m["cost"]["tokens_out"]))
        self.assertEqual(2.35, retro.performance(m)["cost_usd_per_shipped"])
        self.assertIn("Cost: $9.35, an estimate at list prices; bir $3.00, developer $6.00, reviewer $0.35. Tokens: 6 in, 6.0k out",
                      retro.summary(m, []))

    def test_a_reading_without_a_price_leaves_the_story_without_a_cost(self):
        m = self.measure([self.used("reviewer", "r1", "-", 1)])
        self.assertIsNone(story(m, 1)["usage"]["cost_usd"])
        self.assertIsNone(retro.performance(m)["cost_usd_per_shipped"])
        self.assertEqual((9.1, 1), (m["cost"]["cost_usd"], m["cost"]["lines_without_cost"]))
        self.assertIn("$9.10, an estimate at list prices; at least, with 1 reading without a price", retro.summary(m, []))

    def test_a_phase_without_usage_leaves_the_story_without_a_cost(self):
        m = self.measure(self.phase(1, "deployer", "m1"))
        self.assertIsNone(story(m, 1)["usage"]["cost_usd"])
        self.assertEqual(1, m["cost"]["phases_without_usage"])
        self.assertIn("1 phase without usage", retro.summary(m, []))

    def test_a_log_without_usage_has_no_cost(self):
        events, _ = retro.read_log(LOG.splitlines())
        m = retro.metrics(events, "s")
        self.assertIsNone(m["cost"]["cost_usd"])
        self.assertIn("Cost: — (the log holds no usage).", retro.summary(m, []))

    def test_a_usage_without_its_numbers_is_an_anomaly(self):
        m = self.measure([self.used("reviewer", "r1", "cheap", 1)])
        self.assertEqual(1, len(m["anomalies"]))


def fake_metrics(sprint, shipped=1, active=3600, stopped=0, lead=600, agent=300, gate=60, wait=120,
                 merge=60, rounds=1, revises=0, handoffs=0, findings=0, ended=True):
    stories = [{
        "id": number + 1, "outcome": "shipped", "lead_seconds": lead,
        "agent_seconds": {"developer": agent}, "gates": [{"seconds": gate}],
        "wait_seconds": wait, "merge_queue_seconds": merge, "review_rounds": rounds,
        "revises": revises, "handoffs": [None] * handoffs,
        "findings": {"quality": findings} if findings else {},
    } for number in range(shipped)]
    return {"sprint": sprint, "run": {"ended": ended, "active_seconds": active, "stopped_seconds": stopped},
            "stories": stories}


def write_metrics(folder, data):
    folder.mkdir(parents=True)
    (folder / "metrics.json").write_text(json.dumps(data))


class ComparisonTest(unittest.TestCase):
    def test_performance_is_per_shipped_story(self):
        values = retro.performance(fake_metrics(
            "s", shipped=2, active=7200, stopped=600, lead=1800, agent=900, gate=300, wait=120,
            merge=60, rounds=2, revises=1, handoffs=1, findings=4))
        self.assertEqual({
            "shipped": 2,
            "active_seconds_per_shipped": 3600,
            "lead_seconds_median": 1800,
            "agent_seconds_per_shipped": 900,
            "gate_seconds_per_shipped": 300,
            "wait_seconds_per_shipped": 120,
            "merge_queue_seconds_per_shipped": 60,
            "stopped_seconds_per_shipped": 300,
            "review_rounds_per_shipped": 2,
            "revises_per_shipped": 1,
            "handoffs_per_shipped": 1,
            "findings_per_shipped": 4,
            "cost_usd_per_shipped": None,  # an older metrics.json has no cost
        }, values)

    def test_performance_without_shipped_stories_has_no_per_story_values(self):
        values = retro.performance(fake_metrics("s", shipped=0))
        self.assertEqual(0, values["shipped"])
        self.assertTrue(all(value is None for key, value in values.items() if key != "shipped"))

    def test_comparison_uses_the_previous_seven_finished_sprints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for day in range(1, 9):
                folder = root / f"2026-01-{day:02d}"
                write_metrics(folder, fake_metrics(folder.name, ended=day != 6))
            current = root / "2026-01-09"
            write_metrics(current, fake_metrics(current.name))
            write_metrics(root / "2026-02-01", fake_metrics("2026-02-01"))
            result = retro.comparison(fake_metrics(current.name), current)
        self.assertEqual(
            ["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04", "2026-01-05",
             "2026-01-07", "2026-01-08"], result["previous"])

    def test_comparison_median_and_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, active, lead, rounds in (
                    ("2026-01-01", 3600, 1200, 1),
                    ("2026-01-02", 7200, 2400, 3),
                    ("2026-01-03", 10800, 3600, 5)):
                write_metrics(root / name, fake_metrics(
                    name, active=active, lead=lead, rounds=rounds, findings=rounds))
            current = root / "2026-01-04"
            data = fake_metrics(current.name, shipped=2, active=3600, lead=1200, findings=5)
            write_metrics(current, data)
            result = retro.comparison(data, current)
        self.assertEqual(1, result["median"]["shipped"])
        self.assertEqual(7200, result["median"]["active_seconds_per_shipped"])
        self.assertEqual(2400, result["median"]["lead_seconds_median"])
        self.assertEqual(3, result["median"]["review_rounds_per_shipped"])
        self.assertEqual(3, result["median"]["findings_per_shipped"])
        self.assertEqual(2, result["current"]["shipped"])
        self.assertEqual(-75, result["change_pct"]["active_seconds_per_shipped"])
        self.assertEqual(-50, result["change_pct"]["lead_seconds_median"])
        self.assertEqual(67, result["change_pct"]["findings_per_shipped"])
        self.assertEqual(100, result["change_pct"]["shipped"])
        self.assertIsNone(result["change_pct"]["stopped_seconds_per_shipped"])
        self.assertEqual(4, result["improved"])
        self.assertEqual(12, result["comparable"])

    def test_comparison_reads_an_earlier_sprint_from_its_events_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            earlier = root / "2026-01-01"
            earlier.mkdir()
            (earlier / "events.log").write_text(LOG)
            current = root / "2026-01-02"
            current.mkdir()
            data = retro.metrics(retro.read_log(LOG.splitlines())[0], current.name)
            result = retro.comparison(data, current)
        self.assertEqual(["2026-01-01"], result["previous"])
        self.assertEqual(result["current"]["active_seconds_per_shipped"],
                         result["sprints"][0]["active_seconds_per_shipped"])


class CommandTest(unittest.TestCase):
    def test_writes_metrics_json_beside_the_log_and_prints_a_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            sprint = Path(tmp) / "2026-12-19-sprint"
            sprint.mkdir()
            (sprint / "events.log").write_text(LOG)
            result = subprocess.run([sys.executable, str(SCRIPT), str(sprint)], capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            metrics = json.loads((sprint / "metrics.json").read_text())
            self.assertEqual("2026-12-19-sprint", metrics["sprint"])
            self.assertEqual({"previous", "sprints", "sprint", "current", "median", "change_pct", "improved",
                              "comparable"}, set(metrics["comparison"]))
            self.assertIn("| #1 | shipped | 3h 10m |", result.stdout)
            self.assertIn("| 3 | 2 | — |\n", result.stdout)  # #1: three findings, two notes
            self.assertIn("Findings: quality 1, testing 2; notes: env 1, off-plan 1, repo 1.", result.stdout)

    def test_writes_the_comparison_and_prints_its_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_metrics(root / "2026-01-01", fake_metrics("2026-01-01"))
            sprint = root / "2026-12-19-sprint"
            sprint.mkdir()
            (sprint / "events.log").write_text(LOG)
            result = subprocess.run([sys.executable, str(SCRIPT), str(sprint)], capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            metrics = json.loads((sprint / "metrics.json").read_text())
            self.assertEqual(["2026-01-01"], metrics["comparison"]["previous"])
            self.assertIn("## Against the past 7 sprints", result.stdout)
            self.assertIn("Compared with the previous 1 finished sprint: `2026-01-01`.", result.stdout)
            self.assertIn("| Active time per shipped story |", result.stdout)
            self.assertIn("Improved", result.stdout)
            self.assertIn("| 2026-01-01 | 1 |", result.stdout)

    def test_a_folder_without_a_log_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, str(SCRIPT), tmp], capture_output=True, text=True)
            self.assertEqual(1, result.returncode)
            self.assertIn("no events.log", result.stderr)


if __name__ == "__main__":
    unittest.main()
