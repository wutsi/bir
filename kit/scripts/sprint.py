"""Run a sprint's books: its queue, lanes, locks, merge and verify slots, gates, deadlines, run file and events log.

    python3 ~/.bir/kit/scripts/sprint.py start <sprint> [<story> …] [--lanes <n>]
    python3 ~/.bir/kit/scripts/sprint.py components <sprint> <story>=<name>[,<name>…]|all|none …
    python3 ~/.bir/kit/scripts/sprint.py started <sprint> <story>=<session> …
    python3 ~/.bir/kit/scripts/sprint.py drift <sprint> <story> none|expected|revise [--base <sha> --commits <n>
        --expected <n> --paths <paths>]                                          # revise: the defect on stdin
    python3 ~/.bir/kit/scripts/sprint.py report <sprint> <session> [--defect new|same] [--shared] [--unapproved]
        [--unblock <command>]                                                    # the agent's report on stdin
    python3 ~/.bir/kit/scripts/sprint.py answer <sprint> <story> answered|approved|changes|revise|drop    # text on stdin
    python3 ~/.bir/kit/scripts/sprint.py timer <sprint> <story> <gate>
    python3 ~/.bir/kit/scripts/sprint.py wake <sprint> [--alarm <n>] [--status <story>=running|finished|unknown …]
    python3 ~/.bir/kit/scripts/sprint.py add|drop|lost <sprint> <story>          # drop: [--reason <reason>]
    python3 ~/.bir/kit/scripts/sprint.py stop <sprint> <reason>
    python3 ~/.bir/kit/scripts/sprint.py resume <sprint> [--lanes <n>]
    python3 ~/.bir/kit/scripts/sprint.py show <sprint>

Run it in the repository's clone. The `bir` agent, which runs the sprint, tells it what happened, and does what it
prints. It decides every order, and it dispatches, merges and publishes nothing itself. `<sprint>` is the sprint's id,
`YYYY-MM-DD-<slug>`. `--lanes` replaces the profile's `sprint.lanes` for the run.

It prints one action per line. The lines after an action that start with `  | ` are the text that goes with it:

- `components <story> plan=<url>`: read the plan's touched components, and give them with `components`;
- `drift <story> …`: check the plan's drift, and give the result with `drift`;
- `dispatch <agent> <story> lane=<A|-> … prompt="<mode and id>"`: start a new session;
- `resume <agent> <story> lane=<A|-> session=<id>`: resume that session with the text;
- `gate <story> n=<n> agent=<agent> type=<type> session=<id>`: show the text to the user;
- `timer <seconds> # gate #<story> <n>`, `alarm <seconds> # alarm <n>`: start a background `sleep` with that label;
- `stuck <story> …`: show it to the user, and never resume it;
- `info …`: tell the user;
- `publish`: publish the sprint's folder;
- `stopped <reason>`: nothing new is dispatched before a `resume`;
- `end …`: the run is finished.

A dispatch, a resume, a `components` and a `drift` line come again in every output until the command that records them
(`started`, `components`, `drift`): give that command before any other.

It exits 0, or 1 when it refuses: the reason is on stderr, and nothing changed.

The state is `state.json` in the sprint's folder. `run.md` is written from it, never read. `events.log` is written with
sprint-log.sh, and the deadlines are sprint-watchdog.py's. The tokens and the cost come from usage.py: a session it cannot
read is left out of the log, and stops nothing. Standard library only.
"""

from __future__ import annotations

import argparse
import fcntl
import importlib
import io
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
ship = importlib.import_module("ship-state")
verify = importlib.import_module("verify")
watchdog = importlib.import_module("sprint-watchdog")
usage = importlib.import_module("usage")
ReadError = ship.ReadError

PHASES = {"developer": "implement", "reviewer": "review", "deployer": "merge", "tester": "verify", "analyst": "revise",
          "designer": "prototype"}
SLOTS = {"deployer", "tester"}  # they hold a slot: no lane, no lock
CLOSED = {"shipped", "dropped", "skipped"}
FIELDS = ("OUTCOME", "GATE", "STORY", "PRD", "BRANCH", "WORKTREE", "PR", "PLAN", "PROTOTYPE", "STATUS", "APPROVAL", "NEXT",
          "FRICTION", "OFF_PLAN", "FINDINGS", "NOTES")
ANSWERS = {"question": {"answered", "drop"}, "approval": {"answered", "drop"}, "plan": {"revise", "drop"},
           "prototype": {"approved", "answered", "changes", "drop"}}
COUNTS = re.compile(r"verified on (\S+): (\d+) pass, (\d+) fail, (\d+) not verified")
REVISED = "The plan is revised: re-read it where the story's Plan line points, then carry on"
APPROVED = "The prototype is approved: plan."
FAILED = "failed verification of #"
DROPPED = "the user dropped it"
AT_A_GATE = f"{DROPPED} at a gate"
QUERY = """query($owner:String!, $repo:String!, $n:Int!) { repository(owner:$owner, name:$repo) { issue(number:$n) {
  number title state body parent { number }
  subIssues(first:100) { totalCount nodes { number state } }
  blockedBy(first:50) { totalCount nodes { number state } }
  projectItems(first:10) { nodes { project { title } fieldValues(first:50) { nodes {
    ... on ProjectV2ItemFieldSingleSelectValue { name field { ... on ProjectV2SingleSelectField { name } } } } } } }
} } }"""


class Refused(Exception):
    """The command does not fit the run's state: nothing changes."""


# --- The profile ---------------------------------------------------------------------------------------------------


def _items(raw: str) -> list[str]:
    return [item.strip().strip("\"'") for item in raw.strip().strip("[]").split(",") if item.strip()]


def parse_components(lines: list[tuple[int, str]]) -> list[dict]:
    """Each component's name, and its `depends_on` and `locks`, inline or one per line."""
    _, block = verify._block(lines, "components")
    found: list[dict] = []
    base = block[0][0] if block else 0
    key = None
    for indent, text in block:
        if indent == base and text.startswith("-"):
            found.append({"name": "", "depends_on": [], "locks": []})
            indent, text, key = base + 2, text[1:].strip(), None
        if not found:
            continue
        if text.startswith("- ") and key:
            found[-1][key] += _items(text[2:])
        elif indent == base + 2 and ":" in text:
            name, _, raw = text.partition(":")
            key = name.strip() if name.strip() in ("depends_on", "locks") else None
            if key:
                found[-1][key] = _items(raw)
            elif name.strip() == "name":
                found[-1]["name"] = _items(raw)[0] if _items(raw) else ""
    return [component for component in found if component["name"]]


class Profile:
    def __init__(self, root: Path):
        self.values = ship.load_profile(root)
        lines = verify._lines((root / verify.PROFILE).read_text())
        rest, block = verify._block(lines, "sprint")
        limits = (verify._flow_map(rest) if rest else verify._parse_map(block)) or {}
        self.lanes = int(limits.get("lanes") or 4)
        self.watchdog = float(limits.get("watchdog") or 15)
        self.gate_timeout = int(limits.get("gate_timeout") or 30) if limits.get("gate_timeout") != "0" else 0
        self.components = parse_components(lines)
        self.pattern = self.values.get("branch.pattern", "")

    def status(self, key: str) -> str:
        return self.values[f"tracker.statuses.{key}"]

    def touched(self, names: str) -> list[str]:
        """The components named, and every one that depends on them, in the profile's order."""
        known = [component["name"] for component in self.components]
        if names == "all":
            return known
        found = set() if names == "none" else set(_items(names))
        if not found and names != "none" or found - set(known):
            raise Refused(f"components {names}: use {', '.join(known)}, all or none")
        while True:
            more = {c["name"] for c in self.components if found & set(c["depends_on"])} - found
            if not more:
                return [name for name in known if name in found]
            found |= more

    def locks(self, components: list[str]) -> list[str]:
        return list(dict.fromkeys(lock for c in self.components if c["name"] in components for lock in c["locks"]))


# --- The reads of GitHub -------------------------------------------------------------------------------------------


def unticked(body: str) -> str:
    """The unticked items of the `## QA` checklist, by label: `AC2, 2 Decided`."""
    section = re.search(r"^## QA\s*$(.*?)(?=^\*\*Plan:|^## |\Z)", body, re.S | re.M)
    labels = re.findall(r"^\s*[-*+] \[ \] (.+?)(?: — .*)?$", section.group(1) if section else "", re.M)
    counts = {label: labels.count(label) for label in labels}
    return ", ".join(label if n == 1 else f"{n} {label}" for label, n in counts.items()) or "none"


class Reader:
    def __init__(self, values: dict[str, str]):
        self.values = values
        self._repo = ""

    def ready(self) -> list[int]:
        """The issues in Ready, from the board snapshot."""
        path = ship.run("bash", str(SCRIPTS / "gh-board.sh"), "snapshot", self.values["tracker.project"]).strip()
        try:
            items = json.loads(Path(path.splitlines()[-1]).read_text())["items"]
        except (IndexError, OSError, ValueError, KeyError) as error:
            raise ReadError(f"the board snapshot: {error}") from error
        return [item["content"]["number"] for item in items if item.get("content", {}).get("type") == "Issue"
                and item.get("status") == self.values["tracker.statuses.ready"]]

    def story(self, number: int) -> dict:
        self._repo = self._repo or ship.run("gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner").strip()
        owner, _, repo = self._repo.partition("/")
        raw = ship.run("gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"owner={owner}", "-f", f"repo={repo}",
                       "-F", f"n={number}")
        try:
            issue = json.loads(raw)["data"]["repository"]["issue"]
        except (ValueError, KeyError, TypeError) as error:
            raise ReadError(f"#{number}: {error}") from error
        if not issue:
            raise ReadError(f"#{number}: no such issue")
        for name in ("subIssues", "blockedBy"):
            if issue[name]["totalCount"] > len(issue[name]["nodes"]):
                raise ReadError(f"#{number}: its {name} do not fit in one page")
        values = [(item.get("project", {}).get("title"), value["field"].get("name"), value["name"])
                  for item in issue["projectItems"]["nodes"] for value in item["fieldValues"]["nodes"] if value.get("field")]
        children = [child["state"] for child in issue["subIssues"]["nodes"]]
        body = issue["body"] or ""
        plan = re.search(r"^\*\*Plan:\*\*.*?(https?://[^\s)>]+)", body, re.M)
        return {
            "number": number, "title": issue["title"], "closed": issue["state"] == "CLOSED",
            "status": next((v for p, f, v in values if f == "Status" and p == self.values["tracker.project"]), None),
            "parent": (issue["parent"] or {}).get("number"),
            "children": (children.count("CLOSED"), len(children)),
            "blocked_by": [{"number": b["number"], "closed": b["state"] == "CLOSED"} for b in issue["blockedBy"]["nodes"]],
            "priority": next((v for _, f, v in values if f == "Priority"), None),
            "plan": plan.group(1) if plan else None, "qa_left": unticked(body),
        }

    def start(self, number: int) -> dict:
        """ship-state.py's step for the story."""
        try:
            facts = ship.collect(str(number), self.values)
            step, why = ship.decide(facts)
        except ReadError as error:
            return {"step": "unknown", "why": str(error), "pr": None, "first": False, "status": None}
        pr = facts["pr"]["number"] if facts["pr"] else None
        return {"step": step, "why": why.replace("<id>", str(number)).replace("<pr>", str(pr)), "pr": pr,
                "first": step == "implement" and pr is None and not facts["started"], "status": facts["label"]}


# --- A report ------------------------------------------------------------------------------------------------------


def parse_report(text: str) -> dict[str, str]:
    """The contract block of agent-report.md. `-` is an empty value. `NOTES` is last, and takes every line after it."""
    fields: dict[str, str] = {}
    for line in text.splitlines():
        match = re.match(r"([A-Z_]+):\s*(.*)$", line.strip("`").strip())
        if "NOTES" in fields:
            if line.strip() != "```":
                fields["NOTES"] += "\n" + line.rstrip()
        elif match and match.group(1) in FIELDS:
            fields[match.group(1)] = match.group(2).strip()
    fields = {key: "" if value.strip() == "-" else value.strip() for key, value in fields.items()}
    if fields.get("OUTCOME") not in ("done", "handoff", "gate", "blocked") or "NEXT" not in fields:
        raise Refused("no readable report: resume the session, or stop the run")
    if fields["OUTCOME"] == "gate" and fields.get("GATE") not in ANSWERS:
        raise Refused("a gate with no GATE: resume the session, or stop the run")
    number = re.search(r"(\d+)/?$", fields.get("PR", ""))
    fields["PR"] = number.group(1) if number else ""
    return {**dict.fromkeys(FIELDS, ""), **fields}


def entries(value: str) -> list[str]:
    return [entry.strip() for entry in value.split("; ") if entry.strip()]


def assumable(notes: str) -> bool:
    """Every question carries what to assume: a recommendation, or the change of a criterion."""
    lines = [line.strip() for line in notes.splitlines() if line.strip()]
    lines = [line for line in lines if not re.match(r"Not verified:|\d+ decisions?\b", line)]
    return bool(lines) and all("→ wait" not in line and ("→ recommended:" in line or re.match(r"\W*AC\d+: .*→", line))
                               for line in lines)


def one_line(text: str, limit: int = 200) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


# --- The run -------------------------------------------------------------------------------------------------------


def new_story(facts: dict, place: str = "wait") -> dict:
    return {"id": facts["number"], "title": facts["title"], "parent": facts["parent"], "priority": facts["priority"],
            "plan": facts["plan"], "blockers": [b["number"] for b in facts["blocked_by"]], "status": facts["status"],
            "place": place, "components": None, "added": False, "assigned": False, "lane": None, "locks": [], "waits": [],
            "phase": None, "next": None, "awaiting": None, "held": [], "gate": None, "asked": None, "revised": False,
            "carry": None, "rounds": 0, "pr": None, "branch": "", "worktree": "", "last": "", "outcome": "", "verified": "",
            "qa_left": "", "reason": "", "given_up": "", "at": ""}


def rank(story: dict) -> tuple:
    match = re.fullmatch(r"P(\d+)", story["priority"] or "")
    return (int(match.group(1)) if match else 99, story["id"])


class Run:
    """One command on the run. It changes `state` in memory; `commit` writes everything at the end."""

    def __init__(self, state: dict, profile: Profile, reader, now: float, deadlines: Path):
        self.state, self.profile, self.reader, self.now = state, profile, reader, now
        self.lanes = state["lanes"] or profile.lanes
        self.deadlines = deadlines  # sprint-watchdog.py's file
        self.log_lines: list[list[str]] = []
        self.dog: list[list[str]] = []
        self.infos: list[str] = []
        self.shown: set[int] = set()  # the gates this command shows
        self.publish = False

    # Reading the state

    def get(self, number) -> dict:
        story = self.state["stories"].get(str(number).lstrip("#"))
        if story is None:
            raise Refused(f"#{number} is not in this run")
        return story

    def stories(self) -> list[dict]:
        ordered = [self.state["stories"][str(n)] for n in self.state["order"]]
        return ordered + [s for n, s in self.state["stories"].items() if int(n) not in self.state["order"]]

    def queue(self, place: str) -> list[dict]:
        return [s for s in self.stories() if s["place"] == place]

    def running(self) -> list[dict]:
        return [s for s in self.stories() if s["phase"] and s["phase"]["state"] == "running"]

    def slot(self, name: str) -> dict | None:
        """The story whose agent holds the merge or the verify slot. A gate keeps it."""
        return next((s for s in self.queue(name) if s["phase"] or s["gate"]), None)

    # Recording

    def log(self, event: str, story: dict | None = None, **keys) -> None:
        row = [event, f"#{story['id']}" if story else "-", *(f"{k}={'-' if v in ('', None) else v}" for k, v in keys.items())]
        (self.log_lines if self.state["begun"] else self.state["early"]).append(row)

    def info(self, story: dict, text: str) -> None:
        self.infos.append(f"info #{story['id']} {text}")

    def halt(self, reason: str) -> None:
        if not self.state["stopped"]:
            self.state["stopped"] = one_line(reason)
            self.log("run.stop", reason=self.state["stopped"])
            self.spent_by_the_run()
        self.publish = True

    # What the agents used

    def spent(self, session: str, story: dict | None, agent: str, totals: dict) -> None:
        """Log what a session used since its last reading: a resumed session is never counted twice."""
        book = self.state.setdefault("usage", {}).setdefault(session, {"seen": {}})
        for model, row in usage.since_last(totals, book["seen"]).items():
            cost = None if row["cost"] is None else f"{row['cost']:.4f}"
            self.log("llm.usage", story, agent=agent, session=session, model=model, tokens_in=row["in"], tokens_out=row["out"],
                     cache_write=row["cache_write"], cache_read=row["cache_read"], cost_usd=cost, source=row["source"])
        book["seen"] = totals

    def spent_by(self, story: dict, agent: str, session: str) -> None:
        found = usage.session(session)
        if found:
            self.spent(session, story, agent, found[1])
            self.state["usage"][session]["owner"] = found[0]
        self.state.setdefault("unread", {}).pop(session, None)

    def spent_by_the_run(self) -> None:
        """The agents whose report never came, then the `bir` agent's own sessions since the run began."""
        for session, (number, agent) in list(self.state.get("unread", {}).items()):
            found = usage.session(session)
            if found:
                self.spent(session, self.get(number), agent, found[1])
                self.state["usage"][session]["owner"] = found[0]
        if self.state.get("since") is None:
            return
        for owner in sorted({book["owner"] for book in self.state.get("usage", {}).values() if book.get("owner")}):
            totals = usage.own(owner, self.state["since"])
            if totals:
                self.spent(owner, None, "bir", totals)

    # Lanes and locks

    def busy(self, story: dict, locks: list[str]) -> str | None:
        held = {lock for s in self.stories() if s is not story for lock in s["locks"]}
        return next((lock for lock in locks if lock in held), None)

    def free_lane(self) -> str | None:
        used = {s["lane"] for s in self.stories()}
        return next((lane for lane in (chr(65 + i) for i in range(self.lanes)) if lane not in used), None)

    def release(self, story: dict, reason: str) -> None:
        if story["lane"]:
            self.log("lane.free", story, lane=story["lane"], reason=reason)
        story["lane"], story["locks"] = None, []

    def assign(self, story: dict, lane: str) -> None:
        story.update(lane=lane, locks=self.profile.locks(story["components"]), place="lane", assigned=True, waits=[])
        self.log("lane.assign", story, lane=lane, locks=",".join(story["locks"]) or "none")

    def wait(self, story: dict, cause: str) -> None:
        if cause not in story["waits"]:
            story["waits"].append(cause)
            self.log("story.wait", story, on=cause)

    # Phases

    def phase(self, story: dict, agent: str, text: str = "", session: str = "", **keys) -> dict:
        prompt = {"developer": f"implement {story['id']}", "analyst": f"revise {story['id']}", "tester": str(story["id"]),
                  "designer": "the prototype"}.get(agent, str(story["pr"]))
        return {"agent": agent, "prompt": prompt, "text": text, "session": session, "resume": bool(session), "state": "todo",
                "drift": "", "lost": False, "answer": False, **keys}

    def carry_on(self, story: dict, phase: dict) -> None:
        """The story's next phase: in the lane it holds, or in the next free one."""
        if story["place"] == "lane":
            story["phase"] = phase
        else:
            story.update(place="again", next=phase)

    def stage(self, story: dict) -> None:
        self.state["merges"].append(story["id"])
        self.log("merge.staged", story, pr=story["pr"], position=len(self.state["merges"]))
        story.update(place="merge", at=self.stamp())
        self.release(story, "staged")

    def stamp(self) -> str:
        return datetime.fromtimestamp(self.now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Leaving the run

    def skip(self, story: dict, reason: str) -> None:
        story.update(place="skipped", reason=reason)
        self.log("story.skipped", story, reason=reason)
        self.info(story, f"skipped: {reason}")

    def drop(self, story: dict, reason: str, unblock: str = "", blocked_by=None, cascade: bool = True) -> None:
        reason, unblock = one_line(reason), unblock or f"bir-ship {story['id']}"
        self.log("story.dropped", story, reason=reason, blocked_by=blocked_by, unblock=unblock)
        self.info(story, f"dropped: {reason}; then: {unblock}")
        self.release(story, "dropped")
        if story["phase"]:
            self.dog.append(["end", story["id"]])
        for queue in (self.state["merges"], self.state["verifies"]):
            if story["id"] in queue:
                queue.remove(story["id"])
        story.update(place="dropped", reason=reason, phase=None, next=None, gate=None, held=[], awaiting=None)
        if cascade:
            for other in self.queue("wait"):
                if other["place"] == "wait" and story["id"] in other["blockers"]:
                    self.drop(other, f"blocked by #{story['id']} (dropped)", f"bir-ship {story['id']}", story["id"])

    def drop_blocked(self, story: dict, blocker: int) -> None:
        self.drop(story, f"blocked by #{blocker}", f"bir-ship {blocker}", blocker)

    def shipped(self, story: dict) -> None:
        """The deployer is done with it: the verify queue takes it, when the tester has something to do."""
        start = self.reader.start(story["id"])
        if start["step"] == "merge":
            self.halt(f"#{story['id']}: {start['why']}")
            return
        try:
            story["qa_left"] = self.reader.story(story["id"])["qa_left"]
        except ReadError:
            story["qa_left"] = "unknown"
        if story["id"] in self.state["merges"]:
            self.state["merges"].remove(story["id"])
        self.log("story.shipped", story, pr=story["pr"], qa_left=story["qa_left"])
        self.info(story, f"shipped; left to check by hand: {story['qa_left']}")
        self.release(story, "staged")
        story.update(place="shipped", at=self.stamp())
        if start["step"] == "verify":
            story["place"] = "verify"
            self.state["verifies"].append(story["id"])
        else:
            self.unverified(story, start["why"])

    def given_up(self, story: dict) -> str:
        """Why the user gave the story up, or its verification. A state written before `given_up` has only the texts."""
        if "given_up" in story:
            return story["given_up"]
        for reason in (DROPPED, AT_A_GATE, "stuck"):
            if (story["place"] == "dropped" and story["reason"] == reason
                    or story["place"] == "shipped" and story["verified"] == f"not verified: {reason}"
                    or story["place"] == "merge" and self.state["stopped"] == f"#{story['id']}: its deployer is {reason}"):
                return reason
        return ""

    def unverified(self, story: dict, why: str) -> None:
        if story["id"] in self.state["verifies"]:
            self.state["verifies"].remove(story["id"])
        story.update(place="shipped", phase=None, gate=None, verified=f"not verified: {one_line(why)}")
        self.info(story, f"{story['verified']}; to try again: bir-ship {story['id']}")

    def failed(self, story: dict) -> None:
        """Hold back the stories built on a failed one, directly or through another held-back story."""
        self.state["failed"].append(story["id"])
        held = [story["id"]]
        for number in held:
            for other in self.stories():
                if number not in other["blockers"] or other["place"] in CLOSED or other["id"] in held:
                    continue
                if other["place"] == "wait" and not other["assigned"]:
                    held.append(other["id"])
                    self.drop(other, f"{FAILED}{story['id']}", f"gh issue edit {other['id']} --add-blocked-by <bug>",
                              story["id"], cascade=False)
                elif other["place"] != "verify":
                    self.info(other, f"carries on, built on #{story['id']}, whose verification failed")

    # The dispatcher

    def fill(self) -> None:
        """Give every free resource its next story. The order is the skill's: an answered gate, a story that needs a lane
        again, the queue, then the merge and the verify slots."""
        if not self.state["begun"] or self.state["stopped"] or self.state["ended"]:
            return
        for story in self.queue("resume"):
            locks = self.profile.locks(story["components"])
            if not self.busy(story, locks):
                story.update(place="off", locks=locks, phase=story["next"], next=None)
        while (lane := self.free_lane()) and self.take(lane):
            pass
        if self.state["stopped"]:
            return
        for name, queue, agent in (("merge", "merges", "deployer"), ("verify", "verifies", "tester")):
            if self.state[queue] and not self.slot(name):
                head = self.get(self.state[queue][0])
                head["phase"] = self.phase(head, agent)
        if all(s["place"] in CLOSED for s in self.stories()):
            self.end()

    def take(self, lane: str) -> bool:
        """Start one story in the lane. False when none can start."""
        for story in self.queue("again") + self.queue("wait"):
            if story["place"] not in ("again", "wait") or story["components"] is None:
                continue  # dropped with an earlier one, or its plan is not read yet
            if story["place"] == "wait":
                open_ = [b for b in story["blockers"] if self.active(b)]
                if open_:
                    self.wait(story, f"#{open_[0]}")
                    continue
            lock = self.busy(story, self.profile.locks(story["components"]))
            if lock:
                self.wait(story, f"lock:{lock}")
                continue
            if story["place"] == "again":
                phase, story["next"] = story["next"], None
            else:
                phase = self.first_phase(story)
                if self.state["stopped"]:
                    return False
                if phase is None:
                    continue
            self.assign(story, lane)
            story["phase"] = phase
            return True
        return False

    def active(self, number: int) -> bool:
        """The blocker is in the run, and has not shipped."""
        story = self.state["stories"].get(str(number))
        return bool(story) and story["place"] not in CLOSED | {"verify"}

    def first_phase(self, story: dict) -> dict | None:
        """What GitHub says now. None when the story takes no lane: it waits, or it was staged, skipped or dropped."""
        try:
            facts = self.reader.story(story["id"])
        except ReadError as error:
            self.halt(str(error))
            return None
        story.update(blockers=[b["number"] for b in facts["blocked_by"]], plan=facts["plan"], status=facts["status"])
        for blocker in facts["blocked_by"]:
            number = blocker["number"]
            if number in self.state["failed"] and not story["assigned"]:
                self.drop(story, f"{FAILED}{number}", f"gh issue edit {story['id']} --add-blocked-by <bug>", number)
                return None
            if blocker["closed"]:
                continue
            if self.active(number):
                self.wait(story, f"#{number}")
            else:
                self.drop_blocked(story, number)
            return None
        shipped = facts["status"] in (self.profile.status("in_testing"), self.profile.status("done"))
        closed, total = facts["children"]
        if closed < total and not shipped:
            self.skip(story, f"{closed}/{total} children closed")
            return None
        start = self.reader.start(story["id"])
        step, built = start["step"], story["pr"]
        story["pr"] = str(start["pr"]) if start["pr"] else story["pr"]
        if step == "unknown":
            self.halt(f"#{story['id']}: {start['why']}")
        elif step == "merge":
            self.stage(story)
        elif step in ("verify", "shipped", "done") and built:  # it was merged while the run was stopped
            self.shipped(story)
        elif step not in ("implement", "review"):
            self.skip(story, start["why"])
        else:
            text, story["carry"] = story["carry"] or "", None
            phase = self.phase(story, "developer" if step == "implement" else "reviewer", text)
            return {**phase, "drift": "check" if start["first"] else ""}
        return None

    def end(self) -> None:
        self.state["ended"] = self.publish = True
        self.spent_by_the_run()
        self.log("run.end", **self.counts())

    def counts(self) -> dict:
        places = [s["place"] for s in self.stories()]
        counts = {name: places.count(name) for name in ("shipped", "dropped", "skipped")}
        return {**counts, "left": len(places) - sum(counts.values())}

    # The queue

    def build(self, facts: list[dict], explicit: list[int]) -> None:
        for item in facts:
            story = self.state["stories"][str(item["number"])] = new_story(item)
            why = self.refusal(item)
            if why:
                self.skip(story, why)
        waiting = [s["id"] for s in self.queue("wait")]
        for item in facts:
            for blocker in item["blocked_by"]:
                if self.get(item["number"])["place"] == "wait" and not blocker["closed"] and blocker["number"] not in waiting:
                    self.drop_blocked(self.get(item["number"]), blocker["number"])
        left = {s["id"]: s for s in self.queue("wait")}
        while left:
            able = [s for s in left.values() if not set(s["blockers"]) & set(left)]
            if not able:
                raise Refused("the queue has a cycle: " + ", ".join(f"#{n}" for n in sorted(left)))
            first = min(able, key=lambda s: explicit.index(s["id"]) if explicit else rank(s))
            self.state["order"].append(first["id"])
            del left[first["id"]]

    def refusal(self, facts: dict) -> str | None:
        """Why the story does not join the queue. A shipped story comes first: its open sub-issue is a QA bug."""
        if facts["status"] in (self.profile.status("in_testing"), self.profile.status("done")):
            return f"already shipped: {facts['status']}"
        if facts["status"] != self.profile.status("ready"):
            return f"not in {self.profile.status('ready')}: {facts['status'] or 'not on the board'}"
        closed, total = facts["children"]
        return f"{closed}/{total} children closed" if closed < total else None

    def insert(self, story: dict) -> None:
        """Place a story among the waiting ones: after its blockers, before its dependents, then by its rank."""
        order = self.state["order"]
        after = max([order.index(b) + 1 for b in story["blockers"] if b in order and self.active(b)], default=0)
        dependents = [i for i, n in enumerate(order) if story["id"] in self.get(n)["blockers"]]
        last = min(dependents, default=len(order))
        if after > last:
            raise Refused(f"#{story['id']} makes a cycle with #{order[last]}")
        at = after
        for index in range(after, last):
            other = self.get(order[index])
            if other["place"] != "wait" or rank(other) < rank(story):
                at = index + 1
        order.insert(at, story["id"])

    def begin(self) -> None:
        queued = [self.get(n) for n in self.state["order"]]
        if self.state["begun"] or any(s["components"] is None for s in queued):
            return
        early, self.state["begun"], self.state["early"] = self.state["early"], True, []
        self.state["since"] = self.now
        self.log("run.start", lanes=max(1, min(self.lanes, len(queued))), cap=self.lanes, queued=len(queued))
        self.log_lines += early
        for story in queued:
            self.queued(story)
        self.publish = True

    def queued(self, story: dict) -> None:
        self.log("story.queued", story, position=self.state["order"].index(story["id"]) + 1,
                 reason="added" if story["added"] else self.why(story), components=",".join(story["components"]) or "none")

    @staticmethod
    def why(story: dict) -> str:
        after = ", ".join(f"#{b}" for b in story["blockers"])
        return f"{'after ' + after if after else 'no blocker'}, {story['priority'] or 'priority unset'}"

    # The commands

    def components(self, pairs: list[str]) -> None:
        for pair in pairs:
            number, _, names = pair.partition("=")
            story = self.get(number)
            if story["components"] is not None and not story["awaiting"]:
                raise Refused(f"#{story['id']}: its components are known, and its plan did not change")
            if story["place"] in CLOSED:
                raise Refused(f"#{story['id']} is {story['place']}")
            story["components"] = self.profile.touched(names)
            if story["awaiting"]:
                self.replanned(story)
            elif self.state["begun"]:
                self.queued(story)
                self.publish = True
        self.begin()

    def replanned(self, story: dict) -> None:
        """The analyst revised the plan: back to the session that gated, or to the developer."""
        story["awaiting"] = None
        if story["held"]:
            back = story["held"].pop()
            story.update(place="resume", next=self.phase(story, back["agent"], REVISED, back["session"]))
            return
        if story["place"] == "lane" and set(self.profile.locks(story["components"])) - set(story["locks"]):
            self.release(story, "requeued")
            story["place"] = "again"
        self.carry_on(story, self.phase(story, "developer", drift="checked"))

    def started(self, pairs: list[str]) -> None:
        for pair in pairs:
            number, _, session = pair.partition("=")
            story = self.get(number)
            phase = story["phase"]
            if not phase or phase["state"] != "todo" or phase["drift"] == "check":
                raise Refused(f"#{story['id']} has no dispatch to record")
            if phase["resume"] and session not in ("", phase["session"]):
                raise Refused(f"#{story['id']} resumes the session {phase['session']}")
            session = phase["session"] or session
            if not session:
                raise Refused(f"#{story['id']}: give its session, {story['id']}=<session>")
            taken = [s["id"] for s in self.stories() if s is not story and s["phase"] and s["phase"]["session"] == session]
            if taken:
                raise Refused(f"the session {session} is #{taken[0]}'s")
            if phase["agent"] == "reviewer" and not phase["resume"]:
                story["rounds"] += 1
            phase.update(state="running", session=session, lost=False)
            self.state.setdefault("unread", {})[session] = [story["id"], phase["agent"]]
            story["asked"] = None if phase["answer"] else story["asked"]
            keys = {"round": story["rounds"]} if phase["agent"] == "reviewer" else {}
            keys |= {"pr": story["pr"]} if phase["agent"] in ("reviewer", "deployer") else {}
            keys |= {"resume": "yes"} if phase["resume"] else {}
            self.log("phase.start", story, agent=phase["agent"], session=session, phase=PHASES[phase["agent"]],
                     lane=story["lane"], **keys)
            watched = phase["agent"] == "developer"
            self.dog.append(["start", story["id"], "--agent", phase["agent"], "--session", session, "--minutes",
                             self.profile.watchdog, "--branch", story["branch"] if watched else "",
                             "--worktree", story["worktree"] if watched else ""])

    def locate(self, story: dict) -> None:
        """The story's local branch and its worktree, once the developer made them."""
        if not story["branch"]:
            names = [n for n in ship.local_branches() if ship.story_branch(n, str(story["id"]), self.profile.pattern)]
            story["branch"] = names[0] if len(names) == 1 else ""
        if story["branch"]:
            for block in ship.run("git", "worktree", "list", "--porcelain").split("\n\n"):
                if f"branch refs/heads/{story['branch']}" in block.splitlines():
                    story["worktree"] = block.splitlines()[0].removeprefix("worktree ")

    def drift(self, args, defect: str) -> None:
        story = self.get(args.story)
        phase = story["phase"]
        if not phase or phase["drift"] != "check":
            raise Refused(f"#{story['id']} has no drift to check")
        if args.result == "revise" and not defect.strip():
            raise Refused("give the defect on stdin")
        phase["drift"] = "checked"
        if args.result == "none":
            return
        self.log("plan.drift", story, base=args.base, commits=args.commits, expected=args.expected,
                 revise="yes" if args.result == "revise" else "no", paths=args.paths)
        if args.result == "revise":
            story["phase"] = self.phase(story, "analyst", defect.strip())

    def add(self, number: int) -> None:
        known = self.state["stories"].get(str(number))
        if known and known["place"] != "skipped":
            gone = known["place"] != "shipped" and self.given_up(known)
            self.info(known, f"is already in the run: {self.where(known)}" + (
                f"; {DROPPED}, and this sprint never takes it back; to ship it: bir-ship {number}" if gone else ""))
            return
        facts = self.reader.story(number)
        story = new_story(facts)
        why = self.refusal(facts)
        fix = f"bir-groom {number}" if why and why.startswith("not in") else ""
        for blocker in facts["blocked_by"]:
            other = self.state["stories"].get(str(blocker["number"]))
            held = other and other["place"] == "dropped" and other["reason"].startswith(FAILED)
            if why:
                break
            if blocker["number"] in self.state["failed"] or held:
                why = other["reason"] if held else f"{FAILED}{blocker['number']}"
                fix = f"gh issue edit {number} --add-blocked-by <bug>"
            elif not blocker["closed"] and not self.active(blocker["number"]):
                why, fix = f"blocked by #{blocker['number']}", f"bir-ship {blocker['number']}"
        self.state["stories"][str(number)] = story
        if why:
            self.skip(story, why)
            if fix:
                self.info(story, f"to add it later: {fix}")
            return
        story["added"] = True
        self.insert(story)

    def drop_by_user(self, number: str, reason: str) -> None:
        story = self.get(number)
        if story["place"] == "dropped" and not self.given_up(story):  # for a block, or with its blocker
            story["given_up"] = reason or DROPPED
            self.info(story, "was already dropped; it now stays dropped on a resume")
            return
        if story["place"] in CLOSED:
            raise Refused(f"#{story['id']} is {story['place']}")
        story["given_up"] = reason or DROPPED
        if story["place"] == "verify":  # it is shipped: only its verification is given up
            self.dog.append(["end", story["id"]])
            self.unverified(story, reason)
        elif story["phase"] and story["phase"]["agent"] == "deployer" and story["phase"]["state"] == "running":
            self.dog.append(["end", story["id"]])
            story["phase"] = None
            self.halt(f"#{story['id']}: its deployer is {reason}")
        else:
            self.drop(story, reason)

    def answer(self, number: str, decision: str, text: str) -> None:
        story = self.get(number)
        gate = story["gate"]
        if not gate:
            raise Refused(f"#{story['id']} has no open gate")
        if decision not in ANSWERS[gate["type"]] and decision != "assumed":
            raise Refused(f"a {gate['type']} gate takes {', '.join(sorted(ANSWERS[gate['type']]))}")
        if decision in ("answered", "changes") and not text.strip():
            raise Refused("give the answer on stdin")
        self.log("gate.answer", story, decision="answered" if decision == "changes" else decision)
        story["gate"] = None
        text = text.strip()
        if decision == "drop":
            story["given_up"] = AT_A_GATE
            self.drop(story, AT_A_GATE)
            return
        if decision == "revise":
            self.revise(story, gate, gate["notes"])
            return
        agent, session = gate["agent"], gate["session"]
        if decision in ("approved", "changes"):
            back = story["held"].pop()  # the analyst that waits for the prototype
            if decision == "changes":
                story["held"].append({"agent": agent, "session": session, "text": text})
                text = f"The prototype changes the story: {text.rstrip('.')}. Update the story."
            agent, session, text = back["agent"], back["session"], text if decision == "changes" else APPROVED
        story["asked"] = {"notes": gate["notes"], "answer": text}
        phase = self.phase(story, agent, text, session, answer=True)
        if agent in SLOTS:
            story["phase"] = phase
        else:
            story.update(place="resume", next=phase)

    def timer(self, number: str, n: int) -> None:
        story = self.get(number)
        gate = story["gate"]
        if not gate or gate["n"] != n or gate["type"] != "question":
            return
        if not assumable(gate["notes"]):
            self.info(story, f"stays gated: only the user can answer gate {n}")
            self.shown.add(n)
            return
        minutes = self.profile.gate_timeout
        self.info(story, "had no answer: its recommendations are taken")
        self.answer(number, "assumed", f"Unattended: no answer within {minutes} minutes. Take your recommendations as assumed "
                    f"answers and record them (agent-report.md, An assumed answer):\n{gate['notes']}")

    def lost(self, number: str) -> None:
        """The harness cannot resume the session: a new one gets the questions and the answers. Only on a re-run."""
        story = self.get(number)
        phase = story["phase"]
        if not phase or not phase["resume"] or phase["state"] != "todo":
            raise Refused(f"#{story['id']} has no session to resume")
        if not self.state["resumes"]:
            raise Refused("a session of this run cannot be resumed: stop the run, and ask the user")
        agent = phase["agent"]
        if agent in ("developer", "reviewer"):
            start = self.reader.start(story["id"])
            agent = {"implement": "developer", "review": "reviewer"}.get(start["step"])
            if agent is None:
                self.halt(f"#{story['id']}: {start['why']}")
                return
            story["pr"] = str(start["pr"]) if start["pr"] else story["pr"]
        elif agent == "designer":
            agent, story["held"] = "analyst", [h for h in story["held"] if h["agent"] in ("developer", "reviewer")]
        story["phase"] = self.phase(story, agent, self.asked(story, phase), drift="checked" if phase["drift"] else "")

    @staticmethod
    def asked(story: dict, phase: dict) -> str:
        asked = story["asked"]
        if not phase["answer"] or not asked:
            return phase["text"]
        return f"An earlier session asked:\n{asked['notes']}\nThe answer:\n{asked['answer']}"

    # A report

    def report(self, session: str, text: str, args) -> None:
        story = next((s for s in self.running() if s["phase"]["session"] == session), None)
        if story is None:
            raise Refused(f"no running phase has the session {session}")
        r = parse_report(text)
        agent, outcome = story["phase"]["agent"], r["OUTCOME"]
        if outcome == "gate" and r["GATE"] == "plan" and agent in ("developer", "reviewer") and story["revised"] and not args.defect:
            raise Refused(f"#{story['id']} had its plan revised: say --defect same, or --defect new")
        counts = COUNTS.search(r["NOTES"])
        if agent == "tester" and outcome == "done" and not counts and not r["NOTES"].startswith("not verified"):
            raise Refused("the tester's NOTES has no count of its verdicts: resume the session")

        self.dog.append(["end", story["id"]])
        story["pr"] = r["PR"] or story["pr"]
        for key in ("BRANCH", "WORKTREE") if agent == "developer" else ():
            story[key.lower()] = r[key] or story[key.lower()]
        story.update(status=r["STATUS"] or story["status"], last=PHASES[agent], outcome=outcome, reason=one_line(r["NOTES"], 300))
        self.log("phase.end", story, agent=agent, session=session, outcome=outcome, gate=r["GATE"], approval=r["APPROVAL"],
                 next=one_line(r["NEXT"]), pr=story["pr"], findings=r["FINDINGS"])
        self.spent_by(story, agent, session)
        for entry in entries(r["FRICTION"]):
            kind, _, what = entry.partition(":")
            self.log("phase.note", story, agent=agent, session=session, kind=kind.strip(), text=what.strip())
        for entry in entries(r["OFF_PLAN"]):
            self.log("phase.note", story, agent=agent, session=session, kind="off-plan", text=entry)
        story["phase"] = None
        if story["place"] == "off":
            story["locks"] = []

        if outcome == "gate":
            self.gated(story, agent, session, r, args.defect)
        elif outcome == "blocked":
            self.blocked(story, agent, r, args)
        elif not getattr(self, f"after_{agent}")(story, session, r, args):
            self.halt(f"#{story['id']}: nobody routes the {agent}'s {outcome}, NEXT {r['NEXT'] or '-'}, STATUS {r['STATUS'] or '-'}")
        if self.state["stopped"]:
            self.publish = True

    def gated(self, story: dict, agent: str, session: str, r: dict, defect: str | None) -> None:
        self.log("gate.open", story, agent=agent, session=session, type=r["GATE"])
        gate = {"agent": agent, "session": session, "type": r["GATE"], "notes": r["NOTES"], "timer": False}
        if r["GATE"] == "plan" and agent in ("developer", "reviewer") and defect != "same":
            self.log("gate.answer", story, decision="revise")
            self.info(story, f"has a plan defect, which the analyst revises: {one_line(r['NOTES'])}")
            self.revise(story, gate, r["NOTES"])
            return
        if r["PROTOTYPE"]:
            gate["notes"] = f"prototype: {r['PROTOTYPE']}" + (f"\n{r['NOTES']}" if r["NOTES"] else "")
        self.state["gates"] += 1
        story["gate"] = {**gate, "n": self.state["gates"]}
        self.shown.add(self.state["gates"])
        if agent not in SLOTS:
            self.release(story, "gated")
            story["place"] = "gate"
        self.publish = True

    def revise(self, story: dict, gate: dict, defect: str) -> None:
        """The analyst revises the plan in no lane, while the session that gated waits."""
        self.release(story, "gated")
        story["held"].append({"agent": gate["agent"], "session": gate["session"]})
        story.update(place="off", revised=True, phase=self.phase(story, "analyst", defect))

    def blocked(self, story: dict, agent: str, r: dict, args) -> None:
        if agent == "deployer" or args.shared:
            self.halt(f"#{story['id']}: the {agent} is blocked: {r['NOTES']}")
        elif agent == "tester":
            self.unverified(story, r["NOTES"])
        elif agent == "reviewer" and r["APPROVAL"] == "no":
            self.drop(story, f"findings left on the final review: {r['NOTES']}", args.unblock or f"bir-review {story['pr']}")
        else:
            self.drop(story, r["NOTES"] or f"the {agent} is blocked", args.unblock)

    # Each returns False when the report's NEXT, STATUS or APPROVAL has no route.

    def in_status(self, r: dict, *keys: str) -> bool:
        return not r["STATUS"] or r["STATUS"].casefold() in {self.profile.status(key).casefold() for key in keys}

    def after_developer(self, story: dict, session: str, r: dict, args) -> bool:
        if r["OUTCOME"] != "done" or not r["NEXT"].startswith("review") or not story["pr"] or not self.in_status(r, "review"):
            return False
        self.carry_on(story, self.phase(story, "reviewer"))
        return True

    def after_reviewer(self, story: dict, session: str, r: dict, args) -> bool:
        if not self.in_status(r, "review"):
            return False
        if r["OUTCOME"] == "handoff" and r["NEXT"].startswith("implement"):
            self.carry_on(story, self.phase(story, "developer"))
            return True
        if r["OUTCOME"] == "done" and r["APPROVAL"] == "yes" and r["NEXT"].startswith("merge") and story["pr"]:
            self.stage(story)
            return True
        return False

    def after_deployer(self, story: dict, session: str, r: dict, args) -> bool:
        if r["OUTCOME"] == "done":
            if r["NEXT"] not in ("", "none") or not self.in_status(r, "in_testing"):
                return False
            self.shipped(story)
            return True
        agent = {"review": "reviewer", "implement": "developer"}.get(r["NEXT"].split(" ")[0])
        if agent is None:
            return False
        kind = "unapproved" if args.unapproved else "mechanical" if agent == "reviewer" else "semantic"
        self.log("merge.handoff", story, pr=story["pr"], kind=kind, next=r["NEXT"])
        self.state["merges"].remove(story["id"])
        story.update(place="again", next=self.phase(story, agent))
        return True

    def after_tester(self, story: dict, session: str, r: dict, args) -> bool:
        if r["OUTCOME"] != "done" or not self.in_status(r, "done", "in_testing"):
            return False
        counts = COUNTS.search(r["NOTES"])
        if not counts:
            self.unverified(story, r["NOTES"].removeprefix("not verified:"))
            return True
        env, passed, failed, unknown = counts.groups()
        try:
            story["qa_left"] = self.reader.story(story["id"])["qa_left"]
        except ReadError:
            story["qa_left"] = "unknown"
        self.log("story.verified", story, env=env, **{"pass": passed, "fail": failed, "not_verified": unknown},
                 qa_left=story["qa_left"])
        self.state["verifies"].remove(story["id"])
        story.update(place="shipped", verified=f"{env}: {passed} pass, {failed} fail, {unknown} not verified")
        self.info(story, f"verified on {story['verified']}; left to check by hand: {story['qa_left']}")
        if failed != "0":
            self.failed(story)
        return True

    def after_analyst(self, story: dict, session: str, r: dict, args) -> bool:
        if r["OUTCOME"] == "handoff" and r["NEXT"].startswith("build the prototype"):
            brief = f"brief: {r['NOTES']}\nworktree: {r['WORKTREE']}\nprototype: {r['PROTOTYPE']}"
            back = next((h for h in story["held"] if h["agent"] == "designer"), None)
            if back:  # the user's feedback changed the story: the same designer goes on
                story["held"].remove(back)
                brief = f"The story changed: {back['text'].rstrip('.')}. Read the brief again.\n{brief}"
            story["held"].append({"agent": "analyst", "session": session})
            story["phase"] = self.phase(story, "designer", brief, back["session"] if back else "")
            return True
        if r["OUTCOME"] != "done":
            return False
        if r["NEXT"].startswith("plan unchanged"):
            self.drop(story, "its plan is unchanged: the user refused the change", args.unblock or f"revise {story['id']}")
            return True
        story["held"] = [h for h in story["held"] if h["agent"] != "designer"]  # no prototype is left to change
        story["awaiting"] = "components"
        return True

    def after_designer(self, story: dict, session: str, r: dict, args) -> bool:
        return False  # it ends with a gate, or blocked: only the user approves a prototype

    # Waking up, and a re-run

    def wake(self, statuses: list[str]) -> None:
        phases = watchdog.load(self.deadlines)
        for story in self.running():
            phase = phases.get(str(story["id"]))
            if phase and phase["agent"] == "developer":
                self.locate(story)
                phase.update(branch=story["branch"], worktree=story["worktree"])
        watchdog.save(self.deadlines, phases)
        flags = [part for status in statuses for part in ("--status", status)]
        found: dict[str, list[str]] = {"resume": [], "stuck": []}
        for line in self.watch(["check", *flags]):
            words = line.split()
            if len(words) < 4 or words[1] not in found:
                continue
            story = self.get(words[0])
            found[words[1]].append(words[0])
            if words[1] == "resume":
                story["phase"].update(state="todo", resume=True, lost=True, text="", answer=False)
            else:
                self.infos.append(f"stuck {words[0]} agent={words[2]} session={words[3]}")
        if any(found.values()):
            self.log("run.wakeup", recovered=",".join(found["resume"]), stuck=",".join(found["stuck"]))
        self.show_gates()

    def show_gates(self) -> None:
        self.shown |= {s["gate"]["n"] for s in self.stories() if s["gate"]}

    def watch(self, args: list) -> list[str]:
        """One sprint-watchdog.py command. Its story, when it has one, comes after the sprint."""
        out = io.StringIO()
        with redirect_stdout(out):
            watchdog.main([str(a) for a in (args[0], self.state["id"], *args[1:], "--now", self.now)], self.deadlines)
        return out.getvalue().splitlines()

    def resume(self) -> None:
        state = self.state
        if state["ended"]:
            raise Refused(f"{state['id']} is finished: start a new sprint")
        if not state["begun"] and state["stopped"]:
            raise Refused(f"{state['id']} was stopped before it began: start a new sprint")
        if not state["begun"]:
            raise Refused(f"{state['id']} has not begun: give the components that `show` asks for")
        stories = self.stories()
        self.log("run.resume", running=len(self.running()), gated=sum(1 for s in stories if s["gate"]), merges=len(state["merges"]))
        for story in stories:
            story["given_up"] = self.given_up(story)  # before `stopped` goes: an older state has it there
            if story["given_up"] and story["place"] not in CLOSED:  # its deployer ran when the user dropped it
                self.drop(story, story["given_up"], cascade=False)
        state.update(stopped=None, alarm=None, resumes=state["resumes"] + 1)
        self.dog.append(["reset"])
        staged = [self.get(n) for n in state["merges"]]
        for story in stories:
            if story["given_up"]:
                continue
            if story["gate"]:
                story["gate"]["timer"] = False
                continue
            pending = story["next"] or story["phase"]
            if pending and pending["state"] == "todo" and pending["answer"]:
                story["carry"] = self.asked(story, pending)
            story.update(phase=None, next=None)
            if story["place"] in ("verify", "skipped") or story in staged:
                continue
            if story["place"] == "shipped":
                if story["id"] not in state["failed"] and self.reader.start(story["id"])["step"] == "verify":
                    story["place"] = "verify"
                    state["verifies"].append(story["id"])
                continue
            if story["place"] == "dropped" and story["reason"].startswith(FAILED):
                continue
            story.update(place="wait", lane=None, locks=[], waits=[], held=[], awaiting=None)
            if story["id"] not in state["order"]:
                self.insert(story)
        for story in staged:
            if story["gate"]:
                continue
            start = self.reader.start(story["id"])
            if start["step"] == "unknown":
                self.halt(f"#{story['id']}: {start['why']}")
            elif start["step"] in ("verify", "shipped", "done"):
                self.shipped(story)
            elif start["step"] != "merge":
                state["merges"].remove(story["id"])
                story["place"] = "wait"
        self.show_gates()

    # Writing

    def where(self, story: dict) -> str:
        return {"wait": "waiting", "again": "waiting for a lane", "resume": "waiting for a lock", "lane": f"in lane {story['lane']}",
                "off": "in a phase with no lane", "gate": "gated", "merge": "staged", "verify": "shipped"}.get(
                    story["place"], story["place"])

    def actions(self) -> list[str]:
        lines = list(self.infos)
        stopped = self.state["stopped"]
        for story in self.stories():
            number, phase, gate = story["id"], story["phase"], story["gate"]
            lane = f"lane={story['lane'] or '-'}"
            if not stopped and story["place"] not in CLOSED and (story["components"] is None or story["awaiting"]):
                lines.append(f"components {number} plan={story['plan'] or '-'}")
            if phase and phase["state"] == "todo" and (not stopped or phase["lost"]):
                if phase["drift"] == "check":
                    lines.append(f"drift {number} {lane} plan={story['plan'] or '-'}")
                    continue
                if phase["resume"]:
                    lines.append(f"resume {phase['agent']} {number} {lane} session={phase['session']}")
                else:
                    more = f" round={story['rounds'] + 1}" if phase["agent"] == "reviewer" else ""
                    more += f" pr={story['pr']}" if story["pr"] and phase["agent"] in ("developer", "reviewer", "deployer") else ""
                    more += " drift=checked" if phase["drift"] else ""
                    lines.append(f"dispatch {phase['agent']} {number} {lane}{more} prompt=\"{phase['prompt']}\"")
                lines += [f"  | {line}" for line in phase["text"].splitlines()]
            if gate and gate["n"] in self.shown:
                lines.append(f"gate {number} n={gate['n']} agent={gate['agent']} type={gate['type']} session={gate['session']}")
                lines += [f"  | {line}" for line in gate["notes"].splitlines()]
                if gate["type"] == "question" and self.profile.gate_timeout and not gate["timer"] and not stopped:
                    gate["timer"] = True
                    lines.append(f"timer {self.profile.gate_timeout * 60} # gate #{number} {gate['n']}")
        if stopped:
            running = ", ".join(f"#{s['id']}" for s in self.running())
            lines.append(f"stopped {stopped}" + (f" (still running: {running})" if running else ""))
        if self.publish:
            lines.append("publish")
        if self.state["ended"]:
            lines.append("end " + " ".join(f"{k}={v}" for k, v in self.counts().items()))
        return lines

    def alarm(self) -> list[str]:
        """A new alarm, only when no earlier one will ring first."""
        phases = watchdog.load(self.deadlines)
        if not phases:
            return []
        due = max(self.now + 60, min(phase["deadline"] for phase in phases.values()))
        if self.state["alarm"] is not None and self.state["alarm"] <= due:
            return []
        self.state["alarm"], self.state["alarms"] = due, self.state["alarms"] + 1
        return [f"alarm {int(due - self.now)} # alarm {self.state['alarms']}"]

    def commit(self, folder: Path) -> list[str]:
        """The log first: a run that stops right after leaves its lines behind."""
        lines = self.actions()
        folder.mkdir(parents=True, exist_ok=True)
        write_log(folder, self.log_lines)
        for command in self.dog:
            self.watch(command)
        lines += self.alarm()
        for name, text in (("state.json", json.dumps(self.state, indent=1, ensure_ascii=False) + "\n"), ("run.md", self.run_file())):
            draft = folder / f".{name}"
            draft.write_text(text)
            draft.replace(folder / name)
        return lines

    def resume_line(self) -> str:
        if self.state["ended"]:
            return "none: the sprint is finished"
        stories = self.stories()

        def session(s: dict) -> str:
            return f"#{s['id']} ({s['phase']['agent']}, session {s['phase']['session'] or '-'})" if s["phase"] else f"#{s['id']}"

        def listed(numbers) -> str:
            return ", ".join(f"#{n}" for n in numbers)

        parts = [f"ask bir to resume the sprint {self.state['id']}"]
        parts += [f"lane {s['lane']} {session(s)}" for s in sorted((s for s in stories if s["lane"]), key=lambda s: s["lane"])]
        off = ", ".join(session(s) for s in stories if s["place"] == "off")
        gated = ", ".join(f"#{s['id']} ({s['gate']['agent']}, session {s['gate']['session']}, {s['gate']['type']})"
                          for s in stories if s["gate"])
        waiting = listed(s["id"] for s in stories if s["place"] in ("wait", "again", "resume"))
        merges = ", ".join(str(self.get(n)["pr"]) for n in self.state["merges"])
        dropped = ", ".join(f"#{s['id']} ({s['reason']})" for s in stories if s["place"] == "dropped")
        for name, value in (("no lane", off), ("gated", gated), ("merges", merges), ("verify", listed(self.state["verifies"])),
                            ("waiting", waiting), ("dropped", dropped)):
            parts += [f"{name}: {value}"] if value else []
        return "; ".join(parts)

    def run_file(self) -> str:
        stories = self.stories()

        def table(head: str, rows: list[list]) -> list[str]:
            cells = [[str("" if c is None else c).replace("|", "\\|").replace("\n", "<br>") for c in row] for row in rows]
            return [head, "|" + "---|" * (head.count("|") - 1), *("| " + " | ".join(row) + " |" for row in cells), ""]

        lines = [f"# Sprint {self.state['id'][:10]}", "", f"Resume: {self.resume_line()}",
                 "Ids: " + (" ".join(map(str, self.state["ids"])) or "none"),
                 f"Lanes: {sum(1 for s in stories if s['lane'])} of {self.lanes} — merges: 1 at a time"]
        lines += [f"Stopped: {self.state['stopped']}"] if self.state["stopped"] else []
        lines += ["", *table("| # | Lane | Title | Parent | Components | Reason in the queue |", [
            [s["id"], s["lane"] or "-", s["title"], f"#{s['parent']}" if s["parent"] else "-", ", ".join(s["components"] or []) or "-",
             ("added mid-run, " if s["added"] else "") + self.why(s)] for s in stories])]
        lines += ["## Merge queue", "", *table("| PR | Story | Staged at |", [
            [s["pr"], s["id"], s["at"]] for s in map(self.get, self.state["merges"])])]
        lines += ["## Verify queue", "", *table("| Story | Shipped at |", [
            [s["id"], s["at"]] for s in map(self.get, self.state["verifies"])])]
        lines += ["## Progress", "", *table("| # | Status | PR | Phase | Outcome | Verified | QA left | Notes |", [
            [s["id"], s["status"] or "-", s["pr"] or "-", s["last"] or "-",
             s["place"] if s["place"] in CLOSED else s["outcome"] or self.where(s), s["verified"] or "-", s["qa_left"] or "-",
             s["reason"] or "-"] for s in stories])]
        lines += ["## Open gates", "", *table("| # | Agent | Session | Gate | Questions | Answers so far |", [
            [s["id"], s["gate"]["agent"], s["gate"]["session"], s["gate"]["type"], s["gate"]["notes"], "-"]
            for s in stories if s["gate"]])]
        return "\n".join(lines).rstrip() + "\n"


def write_log(folder: Path, rows: list[list[str]]) -> None:
    """One call for every line: the lines of a command are written together."""
    if rows:
        ship.run("bash", str(SCRIPTS / "sprint-log.sh"), str(folder), *[word for row in rows for word in ("--", *row)][1:])


def repository() -> tuple[Path, str]:
    """The checkout, and the clone's git directory."""
    top, common = ship.run("git", "rev-parse", "--path-format=absolute", "--show-toplevel", "--git-common-dir").splitlines()
    return Path(top), common


# --- The command line ----------------------------------------------------------------------------------------------


def number(value: str) -> int:
    if not re.fullmatch(r"#?\d+", value):
        raise argparse.ArgumentTypeError(f"{value} is not a story id")
    return int(value.lstrip("#"))


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    commands = {}
    for name in ("start", "components", "started", "drift", "report", "answer", "timer", "wake", "add", "drop", "lost", "stop",
                 "resume", "show"):
        commands[name] = sub.add_parser(name)
        commands[name].add_argument("sprint")
    commands["start"].add_argument("ids", nargs="*", type=number)
    for name in ("start", "resume"):
        commands[name].add_argument("--lanes", type=int)
    commands["components"].add_argument("pairs", nargs="+")
    commands["started"].add_argument("pairs", nargs="+")
    for name in ("drift", "answer", "timer", "add", "drop", "lost"):
        commands[name].add_argument("story", type=number)
    commands["drift"].add_argument("result", choices=("none", "expected", "revise"))
    commands["drift"].add_argument("--base", default="")
    commands["drift"].add_argument("--commits", type=int, default=0)
    commands["drift"].add_argument("--expected", type=int, default=0)
    commands["drift"].add_argument("--paths", default="")
    commands["report"].add_argument("session")
    commands["report"].add_argument("--defect", choices=("new", "same"))
    commands["report"].add_argument("--shared", action="store_true", help="the block has a cause every lane shares")
    commands["report"].add_argument("--unapproved", action="store_true", help="the deployer found a head no review approved")
    commands["report"].add_argument("--unblock", default="", help="the command that unblocks the story")
    commands["answer"].add_argument("decision", choices=("answered", "approved", "changes", "revise", "drop"))
    commands["timer"].add_argument("gate", type=int)
    commands["wake"].add_argument("--alarm", type=int)
    commands["wake"].add_argument("--status", action="append", default=[])
    commands["drop"].add_argument("--reason", default=DROPPED)
    commands["stop"].add_argument("reason")
    return parser.parse_args(argv)


def start(args, folder: Path, profile: Profile, reader, now: float, deadlines: Path) -> Run:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}-[a-z0-9-]+", args.sprint):
        raise Refused("the sprint's id is YYYY-MM-DD-<slug>")
    if folder.exists():
        raise Refused(f"{args.sprint} exists: resume it, or choose another id")
    ids = list(dict.fromkeys(args.ids))
    numbers = ids or reader.ready()
    if not numbers:
        raise Refused("nothing to ship: no story is in Ready")
    with ThreadPoolExecutor(8) as pool:
        facts = list(pool.map(reader.story, numbers))
    run = Run({"id": args.sprint, "ids": ids, "lanes": args.lanes, "begun": False, "ended": False, "stopped": None, "resumes": 0, "early": [],
               "order": [], "stories": {}, "merges": [], "verifies": [], "failed": [], "gates": 0, "alarm": None, "alarms": 0},
              profile, reader, now, deadlines)
    run.build(facts, ids)
    open_blockers = {item["number"]: {b["number"] for b in item["blocked_by"] if not b["closed"]} for item in facts}
    order = run.state["order"]
    startable = sum(1 for n in order if not (open_blockers.get(n, set()) & set(order)))
    waiting = len(order) - startable
    if waiting:
        starting = min(startable, run.lanes)
        noun = "story waits" if waiting == 1 else "stories wait"
        run.infos.append(f"info lanes: {starting} of {run.lanes} lanes start now, {waiting} {noun} on a blocker")
    run.dog.append(["reset"])
    run.begin()
    return run


def execute(args, run: Run, stdin) -> bool:
    """Apply one command. False when it has nothing to do."""
    state, command = run.state, args.command
    if state["ended"] and command not in ("show", "resume"):
        raise Refused(f"{state['id']} is finished")
    if command == "components":
        run.components(args.pairs)
    elif command == "started":
        run.started(args.pairs)
    elif command == "drift":
        run.drift(args, stdin.read() if args.result == "revise" else "")
    elif command == "report":
        run.report(args.session, stdin.read(), args)
    elif command == "answer":
        run.answer(args.story, args.decision, stdin.read() if args.decision in ("answered", "changes") else "")
    elif command == "timer":
        run.timer(args.story, args.gate)
    elif command == "wake":
        if args.alarm is not None:
            if args.alarm != state["alarms"]:
                return False
            state["alarm"] = None
        run.wake(args.status)
    elif command == "add":
        run.add(args.story)
    elif command == "drop":
        run.drop_by_user(args.story, args.reason)
    elif command == "lost":
        run.lost(args.story)
    elif command == "stop":
        run.halt(args.reason)
    elif command == "resume":
        state["lanes"] = args.lanes or state["lanes"]
        run.lanes = state["lanes"] or run.lanes
        run.resume()
    else:
        run.show_gates()
    return True


def main(argv: list[str] | None = None, reader=None, stdin=None, now: float | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    now, stdin = time.time() if now is None else now, stdin or sys.stdin
    lock = None
    try:
        root, common = repository()
        profile = Profile(root)
        reader = reader or Reader(profile.values)
        args.sprint = Path(args.sprint).name
        folder = root / ".bir/sprints" / args.sprint
        deadlines = watchdog.state_path(args.sprint, common)
        if args.command == "start":
            run = start(args, folder, profile, reader, now, deadlines)
        else:
            if not (folder / "state.json").is_file():
                raise Refused(f"{folder / 'state.json'} is missing: an older bir ran this sprint, or it is not on this machine")
            lock = os.open(folder, os.O_RDONLY)  # two reports may arrive at once
            fcntl.flock(lock, fcntl.LOCK_EX)
            run = Run(json.loads((folder / "state.json").read_text()), profile, reader, now, deadlines)
            if not execute(args, run, stdin):
                return 0
        run.fill()
        lines = run.commit(folder)
    except (Refused, ReadError) as error:
        print(f"sprint: {error}", file=sys.stderr)
        return 1
    finally:
        if lock is not None:
            os.close(lock)
    print("\n".join(lines) if lines else "nothing to do")
    return 0


if __name__ == "__main__":
    sys.exit(main())
