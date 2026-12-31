"""Tests for sprint.py: the queue, the lanes and locks, each report's route, the gates, the wake-ups and a re-run."""

import importlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fake_gh  # noqa: E402
from fake_gh import reply  # noqa: E402

BIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BIR / "kit/scripts"))
sprint = importlib.import_module("sprint")
retro = importlib.import_module("sprint-retro")

SID = "2026-12-28-x"
PROFILE = """platform: github
repository:
  default_branch: main
  story_ref: "Refs #<id>"
tracker:
  project: shop
  statuses:
    backlog: Backlog
    triaged: Triaged
    ready: Ready
    in_progress: In progress
    review: In review
    deploying: Deploying
    in_testing: In Testing
    done: Done
branch:
  pattern: "<type>/<story-id>-<topic>"
sprint:
  lanes: %(lanes)s
  watchdog: 15
  gate_timeout: %(timeout)s
components:
  - name: dto
    path: dto
  - name: server
    path: server
    depends_on: [ dto ]
    locks: [ mysql ]
  - name: web
    path: web
    depends_on:
      - dto
  - name: docs
    path: docs
locks:
  mysql: one database
"""


TEMPLATE = tempfile.TemporaryDirectory()  # one repository, copied for each test


def setUpModule():
    git = ["git", "-C", TEMPLATE.name, "-c", "user.email=t@t", "-c", "user.name=t"]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "init"], check=True)
    (Path(TEMPLATE.name) / ".agents").mkdir()


def tearDownModule():
    TEMPLATE.cleanup()


def write_log(folder, rows):
    """sprint-log.sh's lines, without its process: starting one per command would take most of the suite's time."""
    def quoted(value):
        for raw, escaped in (("\\", "\\\\"), ('"', '\\"'), ("\n", "\\n"), ("\r", "\\r"), ("\t", "\\t")):
            value = value.replace(raw, escaped)
        return f'"{value}"'

    with open(folder / "events.log", "a") as log:
        for event, story, *pairs in rows:
            fields = [("event", event), *([("story", story[1:])] if story != "-" else []), *(p.split("=", 1) for p in pairs)]
            log.write("2026-12-28T10:00:00Z " + " ".join(f"{key}={quoted(value)}" for key, value in fields) + "\n")


class Board:
    """The reads of GitHub and of ship-state.py, from one dict per story."""

    def __init__(self):
        self.stories = {}
        self.broken = set()

    def add(self, number, **facts):
        self.stories[number] = {
            "number": number, "title": f"Story {number}", "closed": False, "status": "Ready", "parent": None,
            "children": (0, 0), "blocked_by": [], "priority": None, "plan": f"https://x/blob/bir/{number}.md",
            "qa_left": "none", "step": "implement", "pr": None, "first": False, **facts}
        return self

    def ready(self):
        return [n for n, s in self.stories.items() if s["status"] == "Ready"]

    def story(self, number):
        if number in self.broken or number not in self.stories:
            raise sprint.ReadError(f"#{number}: no answer")
        s = dict(self.stories[number])
        s["blocked_by"] = [{"number": b, "closed": self.stories[b]["closed"]} for b in s["blocked_by"]]
        return s

    def start(self, number):
        s = self.stories[number]
        if s["step"] == "unknown":
            return {"step": "unknown", "why": "no answer", "pr": None, "first": False, "status": None}
        return {"step": s["step"], "why": f"because {s['step']}", "pr": s["pr"], "first": s["first"], "status": s["status"]}


def report(outcome, next_="-", **keys):
    fields = {"OUTCOME": outcome, "GATE": "-", "STORY": "-", "BRANCH": "-", "WORKTREE": "-", "PR": "-", "PROTOTYPE": "-",
              "STATUS": "-", "APPROVAL": "-", "NEXT": next_, "FRICTION": "-", "OFF_PLAN": "-", "FINDINGS": "-", "NOTES": "-"}
    fields.update(keys)
    return "\n".join(f"{key}: {value}" for key, value in fields.items()) + "\n"


BUILT = lambda pr: report("done", f"review {pr}", PR=pr, STATUS="In review")  # noqa: E731
APPROVED = lambda pr: report("done", f"merge {pr}", PR=pr, STATUS="In review", APPROVAL="yes")  # noqa: E731
FINDINGS = lambda n, pr: report("handoff", f"implement {n}", PR=pr, STATUS="In review", APPROVAL="no")  # noqa: E731
MERGED = lambda pr: report("done", "none", PR=pr, STATUS="In Testing", APPROVAL="yes")  # noqa: E731
VERIFIED = report("done", "none", STATUS="Done", NOTES="verified on test: 3 pass, 0 fail, 0 not verified\n2 covered by tests")
FAILED = report("done", "bir-investigate it", STATUS="In Testing", NOTES="verified on test: 2 pass, 1 fail, 0 not verified")
QUESTION = report("gate", "answer the questions", GATE="question", NOTES="Blue or red? → recommended: blue (the brand)")
PLAN = report("gate", "revise 1", GATE="plan", NOTES="Task 2: names a file that moved")


class SprintCase(unittest.TestCase):
    lanes, timeout = 2, 30

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name).resolve() / "repo"
        shutil.copytree(TEMPLATE.name, self.repo)
        (self.repo / ".agents/project-profile.yaml").write_text(PROFILE % {"lanes": self.lanes, "timeout": self.timeout})
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        for name, stand_in in (("write_log", write_log), ("repository", lambda: (self.repo, str(self.repo / ".git")))):
            patch = mock.patch.object(sprint, name, stand_in)
            patch.start()
            self.addCleanup(patch.stop)
        self.used, self.used_by_main = {}, {}  # what usage.py reads: never this machine's own sessions
        for name, stand_in in (("session", self.used.get), ("own", lambda owner, since: self.used_by_main.get((owner, since)))):
            patch = mock.patch.object(sprint.usage, name, stand_in)
            patch.start()
            self.addCleanup(patch.stop)
        self.board = Board()
        self.now = 1_000_000

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True, check=True).stdout

    def cmd(self, name, *args, stdin="", rc=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = sprint.main([name, SID, *map(str, args)], reader=self.board, stdin=io.StringIO(stdin), now=self.now)
        self.assertEqual(rc, code, out.getvalue() + err.getvalue())
        self.err = err.getvalue()
        return out.getvalue().splitlines()

    def begin(self, *ids, components=None):
        """Start the sprint, and give every queued story its components (`docs`, which holds no lock)."""
        out = self.cmd("start", *ids)
        asked = [int(line.split()[1]) for line in out if line.startswith("components ")]
        given = components or {}
        return self.cmd("components", *[f"{n}={given.get(n, 'docs')}" for n in asked]) if asked else out

    def dispatched(self, *pairs):
        return self.cmd("started", *pairs)

    def report(self, session, text, *args):
        return self.cmd("report", session, *args, stdin=text)

    @property
    def state(self):
        return json.loads((self.repo / f".bir/sprints/{SID}/state.json").read_text())

    def events(self, *names):
        events, bad = retro.read_log((self.repo / f".bir/sprints/{SID}/events.log").read_text().splitlines())
        self.assertEqual([], bad)
        return [e for e in events if not names or e["event"] in names]

    def run_md(self):
        return (self.repo / f".bir/sprints/{SID}/run.md").read_text()

    def has(self, start, lines):
        self.assertTrue(any(line.startswith(start) for line in lines), f"no {start!r} in {lines}")

    def lacks(self, start, lines):
        self.assertFalse(any(line.startswith(start) for line in lines), f"{start!r} in {lines}")

    def stage(self, number, pr):
        """Take a story whose developer is to be dispatched to its staged pull request."""
        self.dispatched(f"{number}=dev{number}")
        self.report(f"dev{number}", BUILT(pr))
        self.dispatched(f"{number}=rev{number}")
        return self.report(f"rev{number}", APPROVED(pr))

    def ship(self, number, pr, step="verify"):
        self.stage(number, pr)
        self.dispatched(f"{number}=dep{number}")
        self.board.stories[number].update(status="In Testing", step=step, closed=True)
        return self.report(f"dep{number}", MERGED(pr))


class QueueTest(SprintCase):
    def order(self):
        return [int(e["story"]) for e in self.events("story.queued")]

    def test_a_tie_goes_to_the_priority_then_the_number(self):
        self.board.add(9).add(3).add(7, priority="P1").add(8, priority="P0")
        self.begin()
        self.assertEqual([8, 7, 3, 9], self.order())

    def test_a_blocker_comes_before_its_dependent_whatever_the_priority(self):
        self.board.add(1, priority="P0", blocked_by=[5]).add(5).add(6, priority="P1")
        self.begin()
        self.assertEqual([6, 5, 1], self.order())

    def test_a_chain_reports_the_lanes_it_can_use(self):
        self.board.add(3).add(2, blocked_by=[3]).add(1, blocked_by=[2])
        out = self.cmd("start")
        self.has("info lanes: 1 of 2 lanes start now, 2 stories wait on a blocker", out)

    def test_a_queue_with_no_waiter_reports_no_lane_info(self):
        self.board.add(1).add(2)
        out = self.cmd("start")
        self.lacks("info lanes:", out)

    def test_one_waiter_reads_as_one_story(self):
        self.board.add(2).add(1, blocked_by=[2])
        out = self.cmd("start")
        self.has("info lanes: 1 of 2 lanes start now, 1 story waits on a blocker", out)

    def test_explicit_ids_give_the_order_and_never_bypass_a_blocker(self):
        self.board.add(1, blocked_by=[3]).add(2).add(3).add(4)
        self.begin(1, 3, 2)
        self.assertEqual([3, 1, 2], self.order())

    def test_an_explicit_id_outside_ready_is_not_added(self):
        self.board.add(1).add(2, status="Backlog").add(3, status="In Testing", closed=True)
        self.begin(1, 2, 3)
        self.assertEqual([1], self.order())
        self.assertEqual({"2": "not in Ready: Backlog", "3": "already shipped: In Testing"},
                         {e["story"]: e["reason"] for e in self.events("story.skipped")})

    def test_an_epic_is_reported_with_its_progress(self):
        self.board.add(1).add(2, children=(3, 5))
        self.begin()
        self.assertEqual(["3/5 children closed"], [e["reason"] for e in self.events("story.skipped")])

    def test_an_epic_whose_children_are_closed_is_a_story(self):
        self.board.add(2, children=(5, 5))
        self.begin()
        self.assertEqual([2], self.order())

    def test_a_blocker_outside_the_queue_drops_the_story_and_its_dependents(self):
        self.board.add(1, blocked_by=[9]).add(2, blocked_by=[1]).add(3).add(9, status="Backlog")
        self.begin()
        self.assertEqual([3], self.order())
        dropped = {e["story"]: (e["reason"], e["unblock"]) for e in self.events("story.dropped")}
        self.assertEqual({"1": ("blocked by #9", "bir-ship 9"), "2": ("blocked by #1 (dropped)", "bir-ship 1")}, dropped)

    def test_a_closed_blocker_blocks_nothing(self):
        self.board.add(1, blocked_by=[9]).add(9, status="Done", closed=True)
        self.begin()
        self.assertEqual([1], self.order())

    def test_a_cycle_starts_nothing(self):
        self.board.add(1, blocked_by=[2]).add(2, blocked_by=[1])
        self.cmd("start", rc=1)
        self.assertIn("cycle: #1, #2", self.err)
        self.assertFalse((self.repo / f".bir/sprints/{SID}").exists())

    def test_a_failed_read_starts_nothing(self):
        self.board.add(1)
        self.board.broken.add(1)
        self.cmd("start", rc=1)
        self.assertFalse((self.repo / f".bir/sprints/{SID}").exists())

    def test_nothing_in_ready_starts_nothing(self):
        self.cmd("start", rc=1)
        self.assertIn("nothing to ship", self.err)

    def test_a_sprint_is_never_started_twice(self):
        self.board.add(1)
        self.begin()
        self.cmd("start", rc=1)
        self.assertIn("resume", self.err)

    def test_nothing_is_dispatched_before_every_component_is_known(self):
        self.board.add(1).add(2)
        out = self.cmd("start")
        self.assertIn("components 1 plan=https://x/blob/bir/1.md", out)
        self.lacks("dispatch", out)
        out = self.cmd("components", "1=docs")
        self.has("components 2", out)
        self.lacks("dispatch", out)
        self.has("dispatch developer 1", self.cmd("components", "2=docs"))

    def test_an_unknown_component_changes_nothing(self):
        self.board.add(1)
        self.cmd("start")
        before = self.state
        self.cmd("components", "1=nope", rc=1)
        self.assertEqual(before, self.state)

    def test_a_component_brings_the_ones_that_depend_on_it(self):
        self.board.add(1).add(2)
        self.begin(components={1: "dto", 2: "none"})
        self.assertEqual({"1": "dto,server,web", "2": "none"},
                         {e["story"]: e["components"] for e in self.events("story.queued")})
        self.assertEqual("mysql", self.events("lane.assign")[0]["locks"])


def used(size, cost, model="m1"):
    return {model: {"in": size, "out": size, "cache_write": size, "cache_read": size, "cost": cost, "source": "harness"}}


class UsageTest(SprintCase):
    def costs(self):
        return [(e.get("story"), e["agent"], e["tokens_out"], e["cost_usd"]) for e in self.events("llm.usage")]

    def test_a_report_logs_what_its_session_used(self):
        self.board.add(1)
        self.begin()
        self.dispatched("1=dev1")
        self.used["dev1"] = ("main", {**used(10, 0.5), **used(3, None, "m2")})
        self.report("dev1", BUILT(57))
        self.assertEqual([("1", "developer", "10", "0.5000"), ("1", "developer", "3", "-")], self.costs())
        kinds = [e["event"] for e in self.events()]
        self.assertEqual("llm.usage", kinds[kinds.index("phase.end") + 1])

    def test_a_resumed_session_logs_only_what_it_added(self):
        self.board.add(1)
        self.begin()
        self.dispatched("1=dev1")
        self.used["dev1"] = ("main", used(10, 0.5))
        self.report("dev1", QUESTION)
        self.cmd("answer", 1, "answered", stdin="blue")
        self.dispatched("1=dev1")
        self.used["dev1"] = ("main", used(14, 0.75))
        self.report("dev1", BUILT(57))
        self.assertEqual([("1", "developer", "10", "0.5000"), ("1", "developer", "4", "0.2500")], self.costs())

    def test_an_unreadable_session_changes_nothing_else(self):
        self.board.add(1)
        self.begin()
        self.dispatched("1=dev1")
        self.has("dispatch reviewer 1", self.report("dev1", BUILT(57)))
        self.assertEqual([], self.costs())

    def test_a_stop_logs_the_running_agents_and_the_bir_agent(self):
        self.board.add(1).add(2)
        self.begin()
        began = self.now
        self.dispatched("1=dev1", "2=dev2")
        self.used["dev1"], self.used["dev2"] = ("main", used(10, 0.5)), ("main", used(20, 1.0))
        self.report("dev1", BUILT(57))
        self.now += 60
        self.used_by_main[("main", began)] = used(5, 0.1)
        self.cmd("stop", "enough")
        self.assertEqual([("1", "developer", "10", "0.5000"), ("2", "developer", "20", "1.0000"), (None, "bir", "5", "0.1000")],
                         self.costs())
        self.used["dev2"] = ("main", used(21, 1.5))
        self.report("dev2", BUILT(58))
        self.assertEqual(("2", "developer", "1", "0.5000"), self.costs()[-1])

    def test_the_end_logs_the_bir_agent_before_run_end(self):
        self.board.add(1)
        self.begin()
        self.used["dev1"] = ("main", used(10, 0.5))
        self.used_by_main[("main", self.now)] = used(5, 0.1)
        self.ship(1, 57)
        self.dispatched("1=t1")
        self.report("t1", VERIFIED)
        self.assertEqual((None, "bir", "5", "0.1000"), self.costs()[-1])
        self.assertEqual(["llm.usage", "run.end"], [e["event"] for e in self.events()][-2:])

    def test_a_run_an_older_bir_began_goes_on(self):
        self.board.add(1)
        self.begin()
        self.dispatched("1=dev1")
        path = self.repo / f".bir/sprints/{SID}/state.json"
        path.write_text(json.dumps({k: v for k, v in self.state.items() if k not in ("usage", "unread", "since")}))
        self.used["dev1"] = ("main", used(10, 0.5))
        self.report("dev1", BUILT(57))
        self.cmd("stop", "enough")
        self.assertEqual([("1", "developer", "10", "0.5000")], self.costs())


class LaneTest(SprintCase):
    def test_no_more_stories_than_lanes(self):
        self.board.add(1).add(2).add(3)
        out = self.begin()
        self.assertIn('dispatch developer 1 lane=A prompt="implement 1"', out)
        self.has("dispatch developer 2 lane=B", out)
        self.lacks("dispatch developer 3", out)

    def test_a_harness_that_runs_fewer_agents_gets_fewer_lanes(self):
        self.board.add(1).add(2)
        self.cmd("start", "--lanes", 1)
        self.lacks("dispatch developer 2", self.cmd("components", "1=docs", "2=docs"))
        self.assertEqual("1", self.events("run.start")[0]["cap"])
        self.has("dispatch developer 2 lane=B", self.cmd("resume", "--lanes", 2))

    def test_a_held_lock_never_idles_a_lane(self):
        self.board.add(1).add(2).add(3)
        out = self.begin(components={1: "server", 2: "server", 3: "web"})
        self.has("dispatch developer 1 lane=A", out)
        self.has("dispatch developer 3 lane=B", out)
        waits = self.events("story.wait")
        self.assertEqual([("2", "lock:mysql")], [(e["story"], e["on"]) for e in waits])

    def test_a_wait_is_logged_once_per_cause(self):
        self.board.add(1).add(2)
        self.begin(components={1: "server", 2: "server"})
        self.dispatched("1=dev1")
        self.report("dev1", BUILT(57))
        self.assertEqual(1, len(self.events("story.wait")))

    def test_a_dependent_waits_for_its_blocker_to_ship(self):
        self.board.add(1).add(2, blocked_by=[1])
        self.lacks("dispatch developer 2", self.begin())
        self.assertEqual("#1", self.events("story.wait")[0]["on"])
        self.lacks("dispatch developer 2", self.stage(1, 57))
        self.dispatched("1=dep1")
        self.board.stories[1].update(status="In Testing", step="verify", closed=True)
        self.has("dispatch developer 2 lane=A", self.report("dep1", MERGED(57)))

    def test_a_dispatch_is_repeated_until_it_is_started(self):
        self.board.add(1).add(2)
        self.begin()
        out = self.dispatched("1=dev1")
        self.has("dispatch developer 2", out)
        self.lacks("dispatch developer 1", out)
        self.assertEqual(["dev1"], [e["session"] for e in self.events("phase.start")])

    def test_a_session_holds_one_phase(self):
        self.board.add(1).add(2)
        self.begin()
        self.dispatched("1=dev1")
        self.cmd("started", "2=dev1", rc=1)
        self.cmd("started", "1=other", rc=1)

    def test_the_start_point_names_the_first_agent(self):
        self.board.add(1, step="review", pr=57)
        self.has('dispatch reviewer 1 lane=A round=1 pr=57 prompt="57"', self.begin())

    def test_a_story_already_approved_is_staged_and_takes_no_lane(self):
        self.board.add(1, step="merge", pr=57)
        self.has('dispatch deployer 1 lane=- pr=57 prompt="57"', self.begin())
        self.assertEqual([], self.events("lane.assign"))
        self.assertEqual(["57"], [e["pr"] for e in self.events("merge.staged")])

    def test_a_start_point_that_stops_skips_the_story(self):
        for step in ("verify", "shipped", "done", "stop", "ask"):
            with self.subTest(step=step):
                self.setUp()
                self.board.add(1, step=step).add(2)
                out = self.begin()
                self.has("dispatch developer 2 lane=A", out)
                self.assertEqual([f"because {step}"], [e["reason"] for e in self.events("story.skipped")])

    def test_an_unknown_start_point_stops_the_run(self):
        self.board.add(1, step="unknown").add(2)
        out = self.begin()
        self.has("stopped", out)
        self.lacks("dispatch", out)
        self.assertIn("no answer", self.events("run.stop")[0]["reason"])

    def test_a_story_that_became_an_epic_is_skipped(self):
        self.board.add(1)
        self.cmd("start")
        self.board.stories[1]["children"] = (0, 2)
        self.lacks("dispatch", self.cmd("components", "1=docs"))
        self.assertEqual("0/2 children closed", self.events("story.skipped")[0]["reason"])

    def test_a_blocker_added_since_drops_the_story(self):
        self.board.add(1).add(9, status="Backlog")
        self.cmd("start")
        self.board.stories[1]["blocked_by"] = [9]
        self.lacks("dispatch", self.cmd("components", "1=docs"))
        self.assertEqual("blocked by #9", self.events("story.dropped")[0]["reason"])


class DriftTest(SprintCase):
    def setUp(self):
        super().setUp()
        self.board.add(1, first=True).add(2)

    def test_a_first_phase_checks_the_drift_before_the_developer(self):
        out = self.begin()
        self.assertIn("drift 1 lane=A plan=https://x/blob/bir/1.md", out)
        self.lacks("dispatch developer 1", out)
        self.assertIn('dispatch developer 1 lane=A drift=checked prompt="implement 1"', self.cmd("drift", 1, "none"))
        self.assertEqual([], self.events("plan.drift"))

    def test_an_expected_drift_needs_no_revise(self):
        self.begin()
        out = self.cmd("drift", 1, "expected", "--base", "abc", "--commits", 2, "--expected", 2, "--paths", "a.kt")
        self.has("dispatch developer 1 lane=A drift=checked", out)
        self.assertEqual(("abc", "2", "2", "no", "a.kt"), tuple(self.events("plan.drift")[0][k] for k in (
            "base", "commits", "expected", "revise", "paths")))

    def drifted(self):
        self.begin()
        return self.cmd("drift", 1, "revise", "--base", "abc", "--commits", 2, "--paths", "a.kt", stdin="a.kt moved")

    def test_any_other_drift_goes_to_the_analyst_in_the_storys_lane(self):
        out = self.drifted()
        self.assertIn('dispatch analyst 1 lane=A prompt="revise 1"', out)
        self.assertIn("  | a.kt moved", out)
        self.assertEqual("yes", self.events("plan.drift")[0]["revise"])

    def test_a_revised_plan_has_its_components_read_again(self):
        self.drifted()
        self.dispatched("1=an1")
        out = self.report("an1", report("done", "implement 1"))
        self.has("components 1", out)
        self.lacks("dispatch developer 1", out)
        self.has("dispatch developer 1 lane=A drift=checked", self.cmd("components", "1=web"))

    def test_a_revised_plan_that_needs_another_lock_sends_the_story_back(self):
        self.board.add(3)
        self.begin(components={1: "docs", 2: "server"})
        self.cmd("drift", 1, "revise", "--base", "abc", "--commits", 1, "--paths", "a.kt", stdin="x")
        self.dispatched("1=an1", "2=dev2")
        self.report("an1", report("done", "implement 1"))
        out = self.cmd("components", "1=server")
        self.lacks("dispatch developer 1", out)
        self.has("dispatch developer 3 lane=A", out)
        self.assertEqual("requeued", self.events("lane.free")[0]["reason"])

    def test_a_refused_revision_drops_the_story(self):
        self.drifted()
        self.dispatched("1=an1")
        self.report("an1", report("done", "plan unchanged"))
        self.assertEqual("revise 1", self.events("story.dropped")[0]["unblock"])


class ReportTest(SprintCase):
    def setUp(self):
        super().setUp()
        self.board.add(1).add(2)
        self.begin()

    def test_a_story_goes_through_its_phases(self):
        self.dispatched("1=dev1")
        self.assertIn('dispatch reviewer 1 lane=A round=1 pr=57 prompt="57"', self.report("dev1", BUILT(57)))
        self.dispatched("1=rev1")
        self.has('dispatch developer 1 lane=A pr=57 prompt="implement 1"', self.report("rev1", FINDINGS(1, 57)))
        self.dispatched("1=dev1b")
        self.has("dispatch reviewer 1 lane=A round=2", self.report("dev1b", BUILT(57)))
        self.dispatched("1=rev1b")
        out = self.report("rev1b", APPROVED(57))
        self.has('dispatch deployer 1 lane=- pr=57 prompt="57"', out)
        self.assertEqual("staged", self.events("lane.free")[0]["reason"])
        self.dispatched("1=dep1")
        self.board.stories[1].update(status="In Testing", step="verify", closed=True, qa_left="AC3, 2 Decided")
        out = self.report("dep1", MERGED(57))
        self.has('dispatch tester 1 lane=- prompt="1"', out)
        self.assertEqual(("57", "AC3, 2 Decided"), tuple(self.events("story.shipped")[0][k] for k in ("pr", "qa_left")))
        self.dispatched("1=test1")
        self.report("test1", VERIFIED)
        event = self.events("story.verified")[0]
        self.assertEqual(("test", "3", "0", "0"), tuple(event[k] for k in ("env", "pass", "fail", "not_verified")))

    def test_a_pull_request_may_be_a_url(self):
        self.dispatched("1=dev1")
        self.has("dispatch reviewer 1 lane=A round=1 pr=57", self.report("dev1", report(
            "done", "review 57", PR="https://github.com/o/r/pull/57", STATUS="In review")))
        self.assertEqual("57", self.events("phase.end")[0]["pr"])

    def test_the_notes_of_a_report_are_logged_after_its_end(self):
        self.dispatched("1=dev1")
        self.report("dev1", report("done", "review 57", PR="57", FRICTION="kit: a script; repo: a rule",
                                   OFF_PLAN="Task 2: another name"))
        events = self.events()
        at = [e["event"] for e in events].index("phase.end")
        self.assertEqual([("kit", "a script"), ("repo", "a rule"), ("off-plan", "Task 2: another name")],
                         [(e["kind"], e["text"]) for e in events[at + 1:at + 4]])

    def test_one_merge_at_a_time_in_approval_order(self):
        self.stage(2, 58)
        out = self.stage(1, 57)
        self.has("dispatch deployer 2", out)
        self.lacks("dispatch deployer 1", out)
        self.dispatched("2=dep2")
        self.board.stories[2].update(status="In Testing", step="verify", closed=True)
        self.has("dispatch deployer 1", self.report("dep2", MERGED(58)))

    def test_one_verification_at_a_time(self):
        self.has("dispatch tester 1", self.ship(1, 57))
        self.dispatched("1=test1")
        self.lacks("dispatch tester 2", self.ship(2, 58))
        self.has("dispatch tester 2", self.report("test1", VERIFIED))

    def test_a_shipped_story_with_nothing_to_verify_is_finished(self):
        self.lacks("dispatch tester", self.ship(1, 57, step="shipped"))
        self.assertIn("because shipped", self.run_md())

    def test_a_shipped_story_with_no_readable_start_point_never_stops_the_run(self):
        out = self.ship(1, 57, step="unknown")
        self.lacks("stopped", out)
        self.has("dispatch developer 2", out)

    def test_a_shipped_story_that_left_its_branch_stops_the_run(self):
        self.has("stopped", self.ship(1, 57, step="merge"))

    def test_a_blocked_tester_drops_nothing(self):
        self.ship(1, 57)
        self.dispatched("1=test1")
        out = self.report("test1", report("blocked", "bir-ship 1", STATUS="In Testing", NOTES="no browser"))
        self.lacks("stopped", out)
        self.assertEqual([], self.events("story.dropped", "story.verified"))
        self.assertIn("no browser", self.run_md())

    def test_a_tester_with_no_environment_verified_nothing(self):
        self.ship(1, 57)
        self.dispatched("1=test1")
        self.report("test1", report("done", "your QA: AC1", STATUS="In Testing", NOTES="not verified: the profile has none"))
        self.assertEqual([], self.events("story.verified"))

    def test_a_blocked_phase_drops_the_story_and_fills_the_lane(self):
        self.board.add(3)
        self.board.add(4, blocked_by=[1])
        self.board.add(5, blocked_by=[4])
        for number in (3, 4, 5):
            self.cmd("add", number)
        self.cmd("components", "3=docs", "4=docs", "5=docs")
        self.dispatched("1=dev1")
        out = self.report("dev1", report("blocked", NOTES="the build is red"))
        self.has("dispatch developer 3 lane=A", out)
        self.assertEqual([("1", "the build is red"), ("4", "blocked by #1 (dropped)"), ("5", "blocked by #4 (dropped)")],
                         [(e["story"], e["reason"]) for e in self.events("story.dropped")])

    def test_a_block_names_the_command_that_unblocks_it(self):
        self.dispatched("1=dev1")
        self.report("dev1", report("blocked", NOTES="needs #9"), "--unblock", "gh issue edit 1 --add-blocked-by 9")
        self.assertEqual("gh issue edit 1 --add-blocked-by 9", self.events("story.dropped")[0]["unblock"])

    def test_spent_reviews_drop_the_story(self):
        self.dispatched("1=dev1")
        self.report("dev1", BUILT(57))
        self.dispatched("1=rev1")
        self.report("rev1", report("blocked", "fix the findings, then rerun review 57", PR="57", APPROVAL="no",
                                   NOTES="F1 stays"))
        self.assertEqual("bir-review 57", self.events("story.dropped")[0]["unblock"])

    def test_a_cause_every_lane_shares_stops_the_run(self):
        self.dispatched("1=dev1", "2=dev2")
        out = self.report("dev1", report("blocked", NOTES="GitHub rate limit"), "--shared")
        self.has("stopped", out)
        self.assertEqual([], self.events("story.dropped"))
        self.board.add(3)
        self.cmd("add", 3)
        self.cmd("components", "3=docs")
        out = self.report("dev2", BUILT(58))
        self.lacks("dispatch", out)
        self.cmd("stop", "again")
        self.assertEqual(1, len(self.events("run.stop")))
        self.assertIn("publish", out)

    def test_a_stopped_run_gives_no_lane_away(self):
        self.board.add(3)
        self.cmd("add", 3)
        self.cmd("components", "3=docs")
        self.dispatched("1=dev1", "2=dev2")
        self.cmd("stop", "the user asked")
        before = len(self.events("lane.assign"))
        self.report("dev1", report("blocked", NOTES="x"))
        self.assertEqual(before, len(self.events("lane.assign")))

    def test_a_story_handed_back_while_stopped_waits_for_the_re_run(self):
        self.stage(1, 57)
        self.dispatched("1=dep1")
        self.cmd("stop", "the user asked")
        before = len(self.events("lane.assign"))
        self.report("dep1", report("handoff", "implement 1", PR="57", STATUS="In review"))
        self.assertEqual(before, len(self.events("lane.assign")))

    def test_a_blocked_deployer_stops_the_run_and_keeps_its_place(self):
        self.stage(1, 57)
        self.dispatched("1=dep1")
        out = self.report("dep1", report("blocked", PR="57", STATUS="Deploying", NOTES="the deployment is red"))
        self.has("stopped", out)
        self.assertEqual([1], self.state["merges"])

    def test_a_deployers_handoff_goes_ahead_of_every_waiting_story(self):
        self.board.add(3)
        self.cmd("add", 3)
        self.cmd("components", "3=docs")
        self.dispatched("2=dev2")
        self.stage(1, 57)
        self.dispatched("1=dep1", "3=dev3")
        self.board.add(4)
        self.cmd("add", 4)
        self.cmd("components", "4=docs")
        out = self.report("dep1", report("handoff", "implement 1", PR="57", STATUS="In review"))
        self.lacks("dispatch", out)
        self.assertEqual(("semantic", "implement 1"), tuple(self.events("merge.handoff")[0][k] for k in ("kind", "next")))
        out = self.report("dev2", report("blocked", NOTES="x"))
        self.has("dispatch developer 1 lane=B", out)
        self.lacks("dispatch developer 4", out)

    def test_a_mechanical_handoff_needs_a_review(self):
        self.stage(1, 57)
        self.dispatched("1=dep1")
        out = self.report("dep1", report("handoff", "review 57", PR="57", STATUS="In review"))
        self.has("dispatch reviewer 1 lane=A round=2", out)
        self.assertEqual("mechanical", self.events("merge.handoff")[0]["kind"])

    def test_a_next_nobody_routes_stops_the_run(self):
        self.dispatched("1=dev1")
        self.has("stopped", self.report("dev1", report("done", "merge 57", PR="57")))

    def test_a_status_that_disagrees_stops_the_run(self):
        self.dispatched("1=dev1")
        self.report("dev1", BUILT(57))
        self.dispatched("1=rev1")
        self.has("stopped", self.report("rev1", report("done", "merge 57", PR="57", STATUS="In progress", APPROVAL="yes")))

    def test_an_unreadable_report_changes_nothing(self):
        self.dispatched("1=dev1")
        before = self.state
        for text in ("", "I am done.", "OUTCOME: staged\nNEXT: x\n", "OUTCOME: gate\nGATE: -\nNEXT: x\n"):
            with self.subTest(text=text):
                self.report_fails("dev1", text)
        self.assertEqual(before, self.state)
        self.assertEqual([], self.events("phase.end"))

    def report_fails(self, session, text, *args):
        self.cmd("report", session, *args, stdin=text, rc=1)

    def test_a_report_of_no_running_session_is_refused(self):
        self.report_fails("nobody", BUILT(57))

    def test_a_testers_report_with_no_count_is_unreadable(self):
        self.ship(1, 57)
        self.dispatched("1=test1")
        self.report_fails("test1", report("done", "none", STATUS="Done", NOTES="all good"))

    def test_a_report_inside_a_fence_is_read(self):
        self.dispatched("1=dev1")
        self.has("dispatch reviewer 1", self.report("dev1", "```\n" + BUILT(57) + "```\n"))


class FailedVerificationTest(SprintCase):
    lanes = 1

    def test_a_failure_holds_back_the_stories_that_never_had_a_lane(self):
        self.board.add(1).add(2, blocked_by=[1]).add(3, blocked_by=[1]).add(4, blocked_by=[3])
        self.begin()
        self.ship(1, 57)
        self.dispatched("1=test1", "2=dev2")
        out = self.report("test1", FAILED)
        dropped = {e["story"]: e["reason"] for e in self.events("story.dropped")}
        self.assertEqual({"3": "failed verification of #1", "4": "failed verification of #1"}, dropped)
        self.has("info #2 carries on", out)
        self.assertEqual("lane", self.state["stories"]["2"]["place"])


class GateTest(SprintCase):
    def setUp(self):
        super().setUp()
        self.board.add(1).add(2).add(3)
        self.begin(components={1: "server", 2: "docs", 3: "docs"})
        self.dispatched("1=dev1", "2=dev2")

    def gate(self, text=QUESTION, session="dev1"):
        return self.report(session, text)

    def test_a_gate_gives_its_lane_and_its_locks_back(self):
        out = self.gate()
        self.assertIn("gate 1 n=1 agent=developer type=question session=dev1", out)
        self.assertIn("  | Blue or red? → recommended: blue (the brand)", out)
        self.assertIn("timer 1800 # gate #1 1", out)
        self.assertIn("publish", out)
        self.has("dispatch developer 3 lane=A", out)
        self.assertEqual("gated", self.events("lane.free")[0]["reason"])
        self.assertIn("Blue or red?", self.run_md())

    def test_an_answer_resumes_the_session_even_with_every_lane_full(self):
        self.gate()
        self.dispatched("3=dev3")
        out = self.cmd("answer", 1, "answered", stdin="red\nand bold")
        at = out.index("resume developer 1 lane=- session=dev1")
        self.assertEqual(["  | red", "  | and bold"], out[at + 1:at + 3])
        self.dispatched("1")
        event = self.events("phase.start")[-1]
        self.assertEqual(("dev1", "-", "yes"), (event["session"], event["lane"], event["resume"]))
        out = self.report("dev1", BUILT(57))
        self.lacks("dispatch reviewer 1", out)
        self.has("dispatch reviewer 1 lane=B", self.report("dev2", report("blocked", NOTES="x")))

    def test_an_answer_waits_for_its_lock(self):
        self.board.add(4)
        self.cmd("add", 4)
        self.cmd("components", "4=server")
        self.gate(session="dev2")
        self.has("dispatch developer 3 lane=B", self.cmd("show"))
        self.gate()
        self.cmd("show")
        self.dispatched("4=dev4", "3=dev3")
        self.lacks("resume developer 1", self.cmd("answer", 1, "answered", stdin="red"))
        self.has("resume developer 1", self.report("dev4", report("blocked", NOTES="x")))

    def test_the_timer_takes_the_recommendations(self):
        self.gate()
        self.dispatched("3=dev3")
        out = self.cmd("timer", 1, 1)
        self.has("resume developer 1", out)
        self.assertIn("  | Unattended: no answer within 30 minutes. Take your recommendations as assumed answers and record "
                      "them (agent-report.md, An assumed answer):", out)
        self.assertIn("  | Blue or red? → recommended: blue (the brand)", out)
        self.assertEqual("assumed", self.events("gate.answer")[0]["decision"])

    def test_the_timer_of_an_answered_gate_does_nothing(self):
        self.gate()
        self.cmd("answer", 1, "answered", stdin="red")
        self.dispatched("1")
        self.gate()
        self.cmd("timer", 1, 1)
        self.assertEqual("2", str(self.state["stories"]["1"]["gate"]["n"]))

    def test_the_timer_keeps_a_gate_only_the_user_can_answer(self):
        for notes in ("Which key? → wait: a credential", "Blue or red?",
                      "Blue? → recommended: blue (x)\nWhich key? → wait: a credential",
                      "Rotate the key? → recommended: yes (it leaked) → wait: a credential"):
            with self.subTest(notes=notes):
                self.setUp()
                self.gate(report("gate", GATE="question", NOTES=notes))
                self.lacks("resume", self.cmd("timer", 1, 1))
                self.assertEqual([], self.events("gate.answer"))

    def test_the_timer_takes_a_change_of_a_criterion(self):
        self.gate(report("gate", GATE="question", NOTES="AC2: a list → a table\nNot verified: the font\n2 decisions recorded"))
        self.has("resume developer 1", self.cmd("timer", 1, 1))

    def test_a_dropped_gate_drops_the_story(self):
        self.gate()
        self.cmd("answer", 1, "drop")
        self.assertEqual("drop", self.events("gate.answer")[0]["decision"])
        self.assertEqual(["1"], [e["story"] for e in self.events("story.dropped")])

    def test_a_plan_gate_is_revised_without_asking(self):
        out = self.gate(PLAN)
        self.assertIn('dispatch analyst 1 lane=- prompt="revise 1"', out)
        self.assertIn("  | Task 2: names a file that moved", out)
        self.lacks("gate 1", out)
        self.has("dispatch developer 3 lane=A", out)
        self.assertEqual("revise", self.events("gate.answer")[0]["decision"])
        self.dispatched("1=an1", "3=dev3")
        self.has("components 1", self.report("an1", report("done", "implement 1")))
        out = self.cmd("components", "1=server")
        self.assertIn("resume developer 1 lane=- session=dev1", out)
        self.assertIn("  | The plan is revised: re-read it where the story's Plan line points, then carry on", out)

    def test_a_second_plan_gate_says_whether_it_is_the_same_defect(self):
        self.gate(PLAN)
        self.dispatched("1=an1")
        self.report("an1", report("done", "implement 1"))
        self.cmd("components", "1=docs")
        self.dispatched("1")
        self.cmd("report", "dev1", stdin=PLAN, rc=1)
        self.assertIn("--defect", self.err)
        out = self.report("dev1", PLAN, "--defect", "same")
        self.has("gate 1", out)
        self.lacks("timer", out)
        self.has("dispatch analyst 1", self.cmd("answer", 1, "revise"))

    def test_a_refused_revision_of_a_gated_plan_drops_the_story(self):
        self.gate(PLAN)
        self.dispatched("1=an1")
        self.report("an1", report("done", "plan unchanged"))
        self.assertEqual("revise 1", self.events("story.dropped")[0]["unblock"])

    def prototype(self):
        self.gate(PLAN)
        self.dispatched("1=an1")
        out = self.report("an1", report("handoff", "build the prototype", WORKTREE="/w", PROTOTYPE="/w/p", NOTES="/w/brief.md"))
        self.has("dispatch designer 1 lane=-", out)
        self.assertIn("  | brief: /w/brief.md", out)
        self.assertIn("  | worktree: /w", out)
        self.assertIn("  | prototype: /w/p", out)
        self.dispatched("1=des1")
        return self.report("des1", report("gate", "approve the prototype", GATE="prototype", PROTOTYPE="/w/p/README.html"))

    def test_a_prototype_is_approved_by_the_user_alone(self):
        out = self.prototype()
        self.assertIn("  | prototype: /w/p/README.html", out)
        self.lacks("timer", out)
        self.lacks("resume", self.cmd("timer", 1, self.state["stories"]["1"]["gate"]["n"]))
        out = self.cmd("answer", 1, "approved")
        self.assertIn("resume analyst 1 lane=- session=an1", out)
        self.assertIn("  | The prototype is approved: plan.", out)
        self.assertEqual("approved", self.events("gate.answer")[-1]["decision"])

    def test_the_timer_never_approves_a_prototype_even_a_recommended_one(self):
        self.gate(PLAN)
        self.dispatched("1=an1")
        self.report("an1", report("handoff", "build the prototype", WORKTREE="/w", PROTOTYPE="/w/p", NOTES="/w/brief.md"))
        self.dispatched("1=des1")
        self.report("des1", report("gate", GATE="prototype", NOTES="Approve? → recommended: yes (it is ready)"))
        self.lacks("resume", self.cmd("timer", 1, self.state["stories"]["1"]["gate"]["n"]))
        self.assertIsNotNone(self.state["stories"]["1"]["gate"])

    def test_a_story_that_waits_for_a_lane_holds_no_lock(self):
        self.gate()
        self.dispatched("3=dev3")
        self.cmd("answer", 1, "answered", stdin="red")
        self.assertEqual(["mysql"], self.state["stories"]["1"]["locks"])
        self.dispatched("1")
        self.report("dev1", BUILT(57))
        self.assertEqual(("again", []), tuple(self.state["stories"]["1"][k] for k in ("place", "locks")))

    def test_only_a_prototype_is_approved(self):
        self.gate()
        self.cmd("answer", 1, "approved", rc=1)

    def test_feedback_goes_to_the_designer(self):
        self.prototype()
        self.has("resume designer 1 lane=- session=des1", self.cmd("answer", 1, "answered", stdin="bigger"))

    def test_feedback_that_changes_the_story_goes_to_the_analyst_first(self):
        self.prototype()
        out = self.cmd("answer", 1, "changes", stdin="two steps")
        self.has("resume analyst 1", out)
        self.assertIn("  | The prototype changes the story: two steps. Update the story.", out)
        self.dispatched("1")
        out = self.report("an1", report("handoff", "build the prototype", WORKTREE="/w", PROTOTYPE="/w/p", NOTES="/w/brief.md"))
        self.has("resume designer 1 lane=- session=des1", out)

    def test_a_changed_story_that_needs_no_prototype_goes_back_to_the_session_that_gated(self):
        self.prototype()
        self.cmd("answer", 1, "changes", stdin="no screen after all")
        self.dispatched("1")
        self.report("an1", report("done", "implement 1"))
        self.has("resume developer 1 lane=- session=dev1", self.cmd("components", "1=docs"))

    def test_a_gated_deployer_keeps_the_merge_slot(self):
        self.report("dev2", BUILT(58))
        self.dispatched("2=rev2")
        self.report("rev2", APPROVED(58))
        self.dispatched("2=dep2")
        self.report("dev1", BUILT(57))
        self.dispatched("1=rev1")
        self.report("rev1", APPROVED(57))
        self.lacks("dispatch deployer", self.report("dep2", QUESTION))
        self.has("resume deployer 2 lane=- session=dep2", self.cmd("answer", 2, "answered", stdin="yes"))


class NoTimerTest(SprintCase):
    timeout = 0

    def test_a_zero_timeout_keeps_every_gate_open(self):
        self.board.add(1)
        self.begin()
        self.dispatched("1=dev1")
        self.lacks("timer", self.report("dev1", QUESTION))


class WakeTest(SprintCase):
    def setUp(self):
        super().setUp()
        self.board.add(1).add(2)
        self.begin()

    def alarm(self, lines):
        found = [re.fullmatch(r"alarm (\d+) # alarm (\d+)", line) for line in lines]
        found = [m for m in found if m]
        return (int(found[0][1]), int(found[0][2])) if found else None

    def test_one_alarm_covers_the_earliest_deadline(self):
        self.assertEqual((900, 1), self.alarm(self.dispatched("1=dev1")))
        self.now += 60
        self.assertIsNone(self.alarm(self.dispatched("2=dev2")))
        self.now += 840
        self.assertEqual((60, 2), self.alarm(self.cmd("wake", "--alarm", 1)))

    def test_an_older_alarm_does_nothing(self):
        self.dispatched("1=dev1")
        self.now += 900
        self.cmd("wake", "--alarm", 1)
        self.assertEqual([], self.cmd("wake", "--alarm", 1))

    def test_a_finished_session_that_never_reported_is_resumed(self):
        self.dispatched("1=dev1", "2=dev2")
        self.now += 900
        out = self.cmd("wake", "--alarm", 1, "--status", "1=finished", "--status", "2=running")
        self.assertIn("resume developer 1 lane=A session=dev1", out)
        self.lacks("resume developer 2", out)
        self.assertEqual("1", self.events("run.wakeup")[0]["recovered"])
        self.dispatched("1")
        self.assertEqual("yes", self.events("phase.start")[-1]["resume"])
        self.assertEqual([], self.events("phase.end"))

    def test_a_silent_running_session_is_shown_and_never_resumed(self):
        self.dispatched("1=dev1")
        out = []
        for number in (1, 2):
            self.now += 900
            out = self.cmd("wake", "--alarm", number, "--status", "1=running")
        self.assertIn("stuck 1 agent=developer session=dev1", out)
        self.assertEqual("1", self.events("run.wakeup")[-1]["stuck"])
        self.has("dispatch developer 2", self.cmd("drop", 1, "--reason", "stuck"))
        self.assertEqual("stuck", self.events("story.dropped")[0]["reason"])

    def test_the_developers_new_branch_is_a_sign_of_progress(self):
        self.dispatched("1=dev1")
        self.now += 900
        self.git("branch", "feat/1-x")
        self.cmd("wake", "--alarm", 1)
        self.now += 900
        self.lacks("resume", self.cmd("wake", "--alarm", 2))
        self.now += 900
        self.has("resume developer 1", self.cmd("wake", "--alarm", 3))

    def test_a_wake_up_shows_every_open_gate_again(self):
        self.dispatched("1=dev1", "2=dev2")
        self.report("dev1", QUESTION)
        self.now += 900
        out = self.cmd("wake", "--alarm", 1)
        self.has("gate 1 n=1", out)
        self.lacks("timer", out)

    def test_a_stuck_tester_drops_no_story(self):
        self.ship(1, 57)
        self.dispatched("1=test1")
        self.cmd("drop", 1, "--reason", "stuck")
        self.assertEqual([], self.events("story.dropped"))


class AddTest(SprintCase):
    lanes = 1

    def setUp(self):
        super().setUp()
        self.board.add(1).add(5).add(6, blocked_by=[5])
        self.begin()

    def order(self):
        return self.state["order"]

    def test_an_added_story_takes_its_place_by_priority(self):
        self.board.add(4, priority="P0")
        self.has("components 4", self.cmd("add", 4))
        self.assertEqual([1, 4, 5, 6], self.order())
        out = self.cmd("components", "4=docs")
        self.assertIn("publish", out)
        event = self.events("story.queued")[-1]
        self.assertEqual(("4", "2", "added"), (event["story"], event["position"], event["reason"]))
        self.assertIn("added mid-run", self.run_md())

    def test_an_added_story_comes_after_its_blockers(self):
        self.board.add(4, priority="P0", blocked_by=[5])
        self.cmd("add", 4)
        self.assertEqual([1, 5, 4, 6], self.order())

    def test_a_story_of_the_run_is_not_added_twice(self):
        self.has("info #5", self.cmd("add", 5))
        self.assertEqual([1, 5, 6], self.order())

    def test_a_story_that_cannot_join_is_skipped_with_the_command(self):
        self.board.add(7, status="Backlog").add(8, blocked_by=[7]).add(9, children=(0, 1))
        for number, text in ((7, "bir-groom 7"), (8, "bir-ship 7"), (9, "0/1 children closed")):
            with self.subTest(number=number):
                self.assertIn(text, "\n".join(self.cmd("add", number)))
        self.assertEqual(["7", "8", "9"], [e["story"] for e in self.events("story.skipped")])
        self.assertEqual([1, 5, 6], self.order())

    def test_a_dependent_of_a_failed_story_cannot_join(self):
        self.ship(1, 57)
        self.dispatched("1=test1")
        self.report("test1", FAILED)
        self.board.add(4, blocked_by=[1])
        self.assertIn("failed verification of #1", "\n".join(self.cmd("add", 4)))


class EndTest(SprintCase):
    def test_a_finished_run_ends_once(self):
        self.board.add(1).add(2, step="stop")
        self.begin()
        self.ship(1, 57)
        self.dispatched("1=test1")
        out = self.report("test1", VERIFIED)
        self.assertIn("end shipped=1 dropped=0 skipped=1 left=0", out)
        self.assertIn("publish", out)
        self.assertEqual(1, len(self.events("run.end")))
        self.cmd("show")
        self.assertEqual(1, len(self.events("run.end")))
        self.assertIn("Resume: none", self.run_md())

    def test_an_open_gate_keeps_the_run_open(self):
        self.board.add(1)
        self.begin()
        self.dispatched("1=dev1")
        self.lacks("end", self.report("dev1", QUESTION))

    def test_the_retro_reads_a_whole_run_with_no_anomaly(self):
        self.board.add(1, first=True).add(2, blocked_by=[1]).add(3)
        self.begin()
        self.cmd("drift", 1, "none")
        self.dispatched("3=dev3")
        self.report("dev3", QUESTION)
        self.cmd("answer", 3, "answered", stdin="red")
        self.dispatched("3")
        self.report("dev3", BUILT(59))
        self.dispatched("3=rev3")
        self.report("rev3", APPROVED(59))
        self.dispatched("3=dep3")
        self.board.stories[3].update(status="In Testing", step="shipped", closed=True)
        self.report("dep3", MERGED(59))
        self.ship(1, 57)
        self.dispatched("1=test1")
        self.report("test1", VERIFIED)
        self.has("end shipped=3", self.ship(2, 58, step="shipped"))
        metrics = retro.metrics(self.events(), SID)
        self.assertEqual([], metrics["anomalies"])
        self.assertEqual({"shipped": 3, "dropped": 0, "skipped": 0, "left": 0}, metrics["counts"]["stories"])


class ResumeTest(SprintCase):
    def setUp(self):
        super().setUp()
        self.board.add(1).add(2).add(3).add(4)
        self.begin()

    def test_each_story_carries_on_from_its_start_point(self):
        self.stage(1, 57)
        self.dispatched("1=dep1", "2=dev2", "3=dev3")
        self.report("dev3", report("blocked", NOTES="x"))
        self.cmd("stop", "the laptop closes")
        self.board.stories[1].update(status="In review", step="merge", pr=57)
        self.board.stories[2].update(status="In review", step="review", pr=58)
        out = self.cmd("resume")
        self.has('dispatch deployer 1 lane=- pr=57', out)
        self.has("dispatch reviewer 2 lane=A", out)
        self.has("dispatch developer 3 lane=B", out)
        self.assertIn(f"Resume: ask bir to resume the sprint {SID}; ", self.run_md())
        event = self.events("run.resume")[0]
        self.assertEqual(("2", "0", "1"), tuple(event[k] for k in ("running", "gated", "merges")))

    def test_a_merge_that_finished_meanwhile_is_shipped(self):
        self.stage(1, 57)
        self.dispatched("1=dep1")
        self.board.stories[1].update(status="In Testing", step="verify", pr=57, closed=True)
        self.has("dispatch tester 1", self.cmd("resume"))
        self.assertEqual(["1"], [e["story"] for e in self.events("story.shipped")])

    def test_the_verify_queue_is_kept_whatever_its_state(self):
        self.ship(1, 57)
        self.dispatched("1=test1")
        self.board.stories[1]["step"] = "shipped"
        self.has("dispatch tester 1", self.cmd("resume"))

    def test_a_story_held_by_a_failed_verification_stays_dropped(self):
        self.board.add(9, blocked_by=[1])
        self.cmd("add", 9)
        self.cmd("components", "9=docs")
        self.ship(1, 57)
        self.dispatched("1=test1")
        self.report("test1", FAILED)
        self.cmd("resume")
        self.assertEqual("dropped", self.state["stories"]["9"]["place"])

    def age(self, number, **facts):
        """Rewrite the story as a sprint.py without the user's mark left it."""
        path = self.repo / f".bir/sprints/{SID}/state.json"
        state = json.loads(path.read_text())
        state["stories"][str(number)].pop("given_up", None)
        state["stories"][str(number)].update(facts)
        path.write_text(json.dumps(state))

    def stays_dropped(self, number, out):
        for agent in ("developer", "reviewer", "deployer", "tester"):
            self.lacks(f"dispatch {agent} {number} ", out)
        state = self.state
        self.assertEqual("dropped", state["stories"][str(number)]["place"])
        self.assertNotIn(number, state["merges"] + state["verifies"])

    def test_a_story_the_user_dropped_stays_dropped(self):
        for reason in ((), ("--reason", "stuck"), ("--reason", "too risky")):
            with self.subTest(reason=reason):
                self.setUp()
                self.dispatched("1=dev1", "2=dev2")
                self.cmd("drop", 2, *reason)
                self.cmd("stop", "the laptop closes")
                for _ in range(2):  # a second resume keeps it dropped too
                    out = self.cmd("resume")
                    self.has("dispatch developer 1", out)
                    self.stays_dropped(2, out)

    def test_a_story_the_user_dropped_at_a_gate_stays_dropped(self):
        self.dispatched("1=dev1", "2=dev2")
        self.report("dev2", QUESTION)
        self.cmd("answer", 2, "drop")
        self.cmd("stop", "the laptop closes")
        self.stays_dropped(2, self.cmd("resume"))

    def test_a_story_dropped_while_its_deployer_runs_is_never_merged(self):
        self.board.add(9, blocked_by=[1])
        self.cmd("add", 9)
        self.cmd("components", "9=docs")
        self.stage(1, 57)
        self.dispatched("1=dep1")
        self.board.stories[1].update(status="In review", step="merge", pr=57)
        self.cmd("drop", 1)
        out = self.cmd("resume", "--lanes", 5)
        self.stays_dropped(1, out)
        self.stays_dropped(9, out)
        self.assertEqual(["1", "9"], [e["story"] for e in self.events("story.dropped")])

    def test_a_verification_the_user_gave_up_is_not_started_again(self):
        self.ship(1, 57)
        self.dispatched("1=test1")
        self.cmd("drop", 1)
        self.lacks("dispatch tester 1", self.cmd("resume"))
        self.assertEqual([], self.state["verifies"])
        self.assertEqual("shipped", self.state["stories"]["1"]["place"])

    def test_a_story_dropped_for_a_block_is_queued_again(self):
        self.dispatched("1=dev1")
        self.report("dev1", report("blocked", NOTES="the user dropped a table"))
        self.cmd("stop", "the laptop closes")
        self.has("dispatch developer 1", self.cmd("resume"))

    def test_a_drop_of_a_story_dropped_for_a_block_is_recorded(self):
        for stopped in (False, True):
            with self.subTest(stopped=stopped):
                self.setUp()
                self.dispatched("1=dev1", "2=dev2")
                self.report("dev1", report("blocked", NOTES="a missing key"))
                self.dispatched("3=dev3")
                if stopped:
                    self.cmd("stop", "the laptop closes")
                out = [line for line in self.cmd("drop", 1) if not line.startswith("stopped ")]
                self.assertEqual(1, len(out), out)
                self.assertRegex(out[0], r"^info #1 .*stays dropped on a resume")
                self.assertEqual("a missing key", self.state["stories"]["1"]["reason"])
                self.assertEqual(1, len(self.events("story.dropped")))
                self.cmd("stop", "the laptop closes")
                out = self.cmd("resume")
                self.has("dispatch developer 2", out)
                self.stays_dropped(1, out)

    def test_a_drop_of_a_dependent_of_a_dropped_story_is_recorded(self):
        self.board.add(9, blocked_by=[2])
        self.cmd("add", 9)
        self.cmd("components", "9=docs")
        self.dispatched("1=dev1", "2=dev2")
        self.report("dev2", report("blocked", NOTES="x"))
        self.cmd("drop", 9)
        self.board.stories[2].update(status="Done", step="done", closed=True)
        self.stays_dropped(9, self.cmd("resume", "--lanes", 5))

    def test_a_story_the_user_dropped_shipped_or_skipped_is_not_dropped_again(self):
        self.board.add(8, status="Backlog")
        self.cmd("add", 8)
        self.ship(1, 57, step="shipped")
        self.cmd("drop", 2)
        for number, place in ((1, "shipped"), (2, "dropped"), (8, "skipped")):
            with self.subTest(number=number):
                before = self.state
                self.cmd("drop", number, rc=1)
                self.assertIn(f"#{number} is {place}", self.err)
                self.assertEqual(before, self.state)

    def test_an_older_state_keeps_the_users_drop(self):
        for reason in ("the user dropped it", "stuck"):
            with self.subTest(reason=reason):
                self.setUp()
                self.cmd("drop", 2, "--reason", reason)
                self.cmd("stop", "the laptop closes")
                self.age(2)
                self.stays_dropped(2, self.cmd("resume"))

    def test_an_older_state_keeps_the_users_drop_at_a_gate(self):
        self.dispatched("1=dev1", "2=dev2")
        self.report("dev2", QUESTION)
        self.cmd("answer", 2, "drop")
        self.age(2)
        self.stays_dropped(2, self.cmd("resume"))

    def test_an_older_state_keeps_the_drop_of_a_story_whose_deployer_ran(self):
        self.stage(1, 57)
        self.dispatched("1=dep1")
        self.board.stories[1].update(status="In review", step="merge", pr=57)
        self.cmd("drop", 1)
        self.age(1)
        self.stays_dropped(1, self.cmd("resume"))

    def test_an_older_state_queues_a_blocked_story_again(self):
        self.dispatched("1=dev1")
        self.report("dev1", report("blocked", NOTES="stuck on a missing key"))
        self.age(1)
        self.has("dispatch developer 1", self.cmd("resume"))

    def test_adding_a_story_the_user_dropped_says_how_to_ship_it(self):
        self.cmd("drop", 2)
        out = "\n".join(self.cmd("add", 2))
        self.assertIn("info #2 is already in the run: dropped", out)
        self.assertIn("the user dropped it", out)
        self.assertIn("bir-ship 2", out)
        self.assertEqual("dropped", self.state["stories"]["2"]["place"])

    def test_a_gate_is_kept_and_its_lost_session_is_replaced(self):
        self.dispatched("1=dev1")
        self.report("dev1", QUESTION)
        self.cmd("answer", 1, "answered", stdin="red")
        self.cmd("lost", 1, rc=1)
        self.dispatched("1")
        self.report("dev1", QUESTION)
        out = self.cmd("resume")
        self.has("gate 1 n=2", out)
        self.assertIn("timer 1800 # gate #1 2", out)
        self.has("resume developer 1", self.cmd("answer", 1, "answered", stdin="blue"))
        out = self.cmd("lost", 1)
        self.has('dispatch developer 1 lane=- prompt="implement 1"', out)
        self.assertIn("  | Blue or red? → recommended: blue (the brand)", out)
        self.assertIn("  | blue", out)

    def test_an_answer_not_delivered_before_the_stop_is_not_lost(self):
        self.dispatched("1=dev1")
        self.report("dev1", QUESTION)
        self.cmd("answer", 1, "answered", stdin="red")
        out = self.cmd("resume")
        self.has("dispatch developer 1", out)
        self.assertIn("  | red", out)

    def test_a_finished_sprint_is_not_resumed(self):
        for number in (1, 2, 3, 4):
            self.cmd("drop", number)
        self.cmd("resume", rc=1)

    def test_a_sprint_stopped_before_it_began_is_over(self):
        shutil.rmtree(self.repo / f".bir/sprints/{SID}")
        self.cmd("start")
        self.cmd("resume", rc=1)
        self.assertIn("`show`", self.err)
        self.lacks("components", self.cmd("stop", "the user dropped #2"))
        self.lacks("components", self.cmd("show"))
        self.cmd("resume", rc=1)
        self.assertIn("start a new sprint", self.err)
        self.assertNotIn("components", self.err)

    def test_the_late_report_of_a_dropped_story_changes_nothing(self):
        self.dispatched("1=dev1", "2=dev2")
        self.cmd("drop", 2)
        before = self.state
        self.cmd("report", "dev2", stdin=BUILT(58), rc=1)
        self.assertEqual(before, self.state)

    def test_a_sprint_with_no_state_is_not_guessed(self):
        (self.repo / f".bir/sprints/{SID}/state.json").unlink()
        self.cmd("resume", rc=1)
        self.assertIn("state.json", self.err)


class CommandLineTest(SprintCase):
    """The script itself, with git, gh and sprint-log.sh real, but for GitHub's answers."""

    def test_a_run_from_the_shell(self):
        issue = {**ReaderTest.ISSUE, "subIssues": {"totalCount": 0, "nodes": []}, "projectItems": {"nodes": [{
            "project": {"title": "shop"}, "fieldValues": {"nodes": [{"name": "Ready", "field": {"name": "Status"}}]}}]}}
        # A board read once is kept in the clone: ship-state.py and the queue read it there.
        cache = {"project": "shop", "items": [{"content": {"type": "Issue", "number": 42}, "status": "Ready"}]}
        (self.repo / ".git/agent-board.json").write_text(json.dumps(cache))
        self.git("remote", "add", "origin", str(self.repo))
        env = fake_gh.install(self.repo.parent / "gh", [
            ("repo view", [reply("o/r\n")]), ("api graphql", [reply(json.dumps({"data": {"repository": {"issue": issue}}}))]),
            ("api repos/o/r/issues/42", [reply('{"labels": [], "total": 0, "completed": 0}\n')]), ("api -X GET", [reply("")])])

        def shell(*args, stdin=""):
            result = subprocess.run([sys.executable, str(BIR / "kit/scripts/sprint.py"), *args], cwd=self.repo, env=env,
                                    input=stdin, capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            return result.stdout.splitlines()

        self.has("components 42 plan=https://x/blob/bir/p.md", shell("start", SID))
        self.has("drift 42 lane=A", shell("components", SID, "42=docs"))
        self.has("dispatch developer 42 lane=A", shell("drift", SID, "42", "none"))
        self.has("alarm 900 # alarm 1", shell("started", SID, "42=dev"))
        out = shell("report", SID, "dev", stdin=report("blocked", NOTES='a "quote" and a \\ slash'))
        self.has("end shipped=0 dropped=1 skipped=0 left=0", out)
        self.assertEqual(["run.start", "story.queued", "lane.assign", "phase.start", "phase.end", "story.dropped", "lane.free",
                          "run.end"], [e["event"] for e in self.events()])
        self.assertEqual('a "quote" and a \\ slash', self.events("story.dropped")[0]["reason"])


class ReaderTest(unittest.TestCase):
    """The real reader, against a fake gh."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    def read(self, issue, number=42):
        rules = [("repo view", [reply("o/r\n")]),
                 ("api graphql", [reply(json.dumps({"data": {"repository": {"issue": issue}}}))])]
        path = os.environ["PATH"]
        os.environ["PATH"] = fake_gh.install(self.folder / "gh", rules)["PATH"]
        self.addCleanup(os.environ.__setitem__, "PATH", path)
        return sprint.Reader({"tracker.project": "shop"}).story(number)

    ISSUE = {
        "number": 42, "title": "T", "state": "OPEN", "parent": {"number": 7},
        "body": "x\n- [ ] not QA\n## QA\n- [x] AC1 — a\n- [ ] AC2 — b\n- [ ] Decided — c: d\n- [ ] Decided — e: f\n"
                "**Plan:** [p](https://x/blob/bir/p.md)\n- [ ] after\n",
        "subIssues": {"totalCount": 2, "nodes": [{"number": 1, "state": "CLOSED"}, {"number": 2, "state": "OPEN"}]},
        "blockedBy": {"totalCount": 1, "nodes": [{"number": 9, "title": "b", "state": "CLOSED"}]},
        "projectItems": {"nodes": [{"fieldValues": {"nodes": [{}, {"name": "P1", "field": {"name": "Priority"}}]}}]},
    }

    def test_a_story_is_read_whole(self):
        story = self.read(self.ISSUE)
        self.assertEqual((1, 2), story["children"])
        self.assertEqual([{"number": 9, "closed": True}], story["blocked_by"])
        self.assertEqual(("P1", 7, "https://x/blob/bir/p.md", "AC2, 2 Decided"),
                         tuple(story[k] for k in ("priority", "parent", "plan", "qa_left")))

    def test_a_truncated_page_is_refused(self):
        with self.assertRaises(sprint.ReadError):
            self.read({**self.ISSUE, "blockedBy": {"totalCount": 51, "nodes": self.ISSUE["blockedBy"]["nodes"]}})

    def test_a_missing_story_is_refused(self):
        with self.assertRaises(sprint.ReadError):
            self.read(None)


if __name__ == "__main__":
    unittest.main()
