"""A sprint's facts for its retro: read the events log, count where the time went, write metrics.json beside it.

Usage:
    python3 ~/.bir/kit/scripts/sprint-retro.py .bir/sprints/<id>

Reads `<sprint>/events.log` (written by sprint-log.sh: the UTC time, then `key="value"` fields), writes
`<sprint>/metrics.json` and prints a short Markdown summary. Every number is counted from the log, never estimated:
the `bir-retro-sprint` skill reads them and explains them. Durations are in seconds.

- The run: wall time from `run.start` to `run.end` (or the last line), the time stopped (each `run.stop` to the next
  `run.resume`), the active time (wall minus stopped), and lane use (the time stories held a lane over lanes × active).
- A story: its outcome (the last of shipped, dropped; else skipped; else left), its lead time (first `lane.assign` to
  shipped or dropped, or the last line), each phase (a `phase.start` to the `phase.end` of the same session), the
  agent time per agent, the gates (`gate.open` to `gate.answer`: your time), the wait for a lane (each first
  `story.wait` to the next `lane.assign`), the merge queue (`merge.staged` to the deployer's `phase.start`), the review
  rounds, the plan revisions, the deployer's handoffs and the tester's verdicts (`story.verified`);
  the agents' notes (`phase.note`: friction by kind, and where the code left the plan) and the reviewer's blocking findings by category (a `phase.end`'s `findings`), as the
  agents reported them.
- The comparison: the sprint's metrics per shipped story against the previous 7 finished sprint folders beside it,
  their median and the change, and each sprint's history row.
- Anomalies: an unknown event, a phase without its end, a phase started twice, a note kind or a finding category
  outside the closed sets below. A line that does not parse is reported by its number and skipped.

Standard library only.
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

# The closed set sprint-log.sh writes (its EVENTS).
EVENTS = {
    "run.start", "run.resume", "run.wakeup", "run.stop", "run.end", "story.queued", "story.skipped", "story.wait",
    "lane.assign", "lane.free", "phase.start", "phase.end", "gate.open", "gate.answer", "merge.staged",
    "merge.handoff", "story.shipped", "story.verified", "story.dropped", "phase.note", "plan.drift",
}
# A note's kind: a FRICTION kind of agent-report.md, or `off-plan` (its OFF_PLAN).
NOTE_KINDS = {"plan", "repo", "kit", "env", "tooling", "off-plan"}
# A FINDINGS category of agent-report.md.
FINDING_CATEGORIES = {"acceptance", "plan", "quality", "architecture", "testing", "readiness", "hygiene", "domain", "conflict"}
# The metrics compared with the previous sprints: key, label, kind, whether a higher value is better.
PERFORMANCE = (
    ("shipped", "Shipped stories", "count", True),
    ("active_seconds_per_shipped", "Active time per shipped story", "duration", False),
    ("lead_seconds_median", "Median lead time per shipped story", "duration", False),
    ("agent_seconds_per_shipped", "Agent time per shipped story", "duration", False),
    ("gate_seconds_per_shipped", "Your gates per shipped story", "duration", False),
    ("wait_seconds_per_shipped", "Wait for a lane per shipped story", "duration", False),
    ("merge_queue_seconds_per_shipped", "Merge queue per shipped story", "duration", False),
    ("stopped_seconds_per_shipped", "Stopped time per shipped story", "duration", False),
    ("review_rounds_per_shipped", "Review rounds per shipped story", "ratio", False),
    ("revises_per_shipped", "Plan revisions per shipped story", "ratio", False),
    ("handoffs_per_shipped", "Handoffs per shipped story", "ratio", False),
    ("findings_per_shipped", "Blocking findings per shipped story", "ratio", False),
)
# The columns of the per-sprint history table.
HISTORY = (
    ("active_seconds_per_shipped", "Active/story", "duration"),
    ("lead_seconds_median", "Lead", "duration"),
    ("agent_seconds_per_shipped", "Agents/story", "duration"),
    ("gate_seconds_per_shipped", "Gates/story", "duration"),
    ("review_rounds_per_shipped", "Rounds/story", "ratio"),
    ("findings_per_shipped", "Findings/story", "ratio"),
)
LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)((?: [a-z][a-z_]*=\"(?:[^\"\\]|\\.)*\")+)$")
FIELD = re.compile(r" ([a-z][a-z_]*)=\"((?:[^\"\\]|\\.)*)\"")
ESCAPES = {"\\": "\\", '"': '"', "n": "\n", "r": "\r", "t": "\t"}


def parse_time(text: str) -> float:
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def iso(at: float) -> str:
    return datetime.fromtimestamp(at, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _unescape(value: str) -> str:
    return re.sub(r"\\(.)", lambda m: ESCAPES.get(m.group(1), m.group(1)), value)


def parse_line(line: str) -> dict | None:
    """One event: `at` (epoch seconds) and its fields, unescaped; None when the line is not one."""
    match = LINE.match(line.rstrip("\n"))
    if not match:
        return None
    fields = {key: _unescape(value) for key, value in FIELD.findall(match.group(2))}
    if "event" not in fields:
        return None
    return {"at": parse_time(match.group(1)), **fields}


def read_log(lines) -> tuple[list[dict], list[int]]:
    """The events, and the numbers of the lines that are not one (blank lines are ignored)."""
    events, bad = [], []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        event = parse_line(line)
        if event is None:
            bad.append(number)
        else:
            events.append(event)
    return events, bad


def parse_findings(value: str | None, where: str, anomalies: list[str]) -> dict[str, int]:
    """A `findings` value, `<category>:<n>,…`, as counts; `-` or nothing is none, a bad part an anomaly."""
    counts: dict[str, int] = {}
    if not value or value == "-":
        return counts
    for part in value.split(","):
        category, _, number = part.strip().partition(":")
        if not number.isdigit():
            anomalies.append(f"{where}: finding count {part.strip()} is not <category>:<n>")
        elif category not in FINDING_CATEGORIES:
            anomalies.append(f"{where}: unknown finding category {category}")
        else:
            counts[category] = counts.get(category, 0) + int(number)
    return counts


def _story(stories: dict, number: int) -> dict:
    return stories.setdefault(number, {
        "id": number, "outcome": None, "skipped": False, "reason": None, "first_assign": None, "closed_at": None,
        "phases": [], "agent_seconds": {}, "gates": [], "wait_seconds": 0, "merge_queue_seconds": 0,
        "review_rounds": 0, "revises": 0, "handoffs": [], "qa_left": None, "verified": None, "pr": None,
        "notes": [], "findings": {}, "_gate": None, "_wait": None, "_staged": None,
    })


def metrics(events: list[dict], sprint: str) -> dict:
    anomalies: list[str] = []
    stories: dict[int, dict] = {}
    open_phases: dict[str, dict] = {}
    held: dict[str, float] = {}  # lane -> since
    lane_seconds = 0.0
    waits: dict[str, float] = {}
    stops, resumes, wakeups = [], 0, 0
    stopped_at = None
    stopped = 0.0
    lanes = None
    start = events[0]["at"] if events else None
    end = None
    last = events[-1]["at"] if events else None

    for e in events:
        at, kind = e["at"], e["event"]
        s = _story(stories, int(e["story"])) if e.get("story", "").isdigit() else None
        if kind not in EVENTS:
            anomalies.append(f"unknown event {kind} at {iso(at)}")
            continue
        if kind == "run.start":
            start = at if start is None else min(start, at)
            lanes = int(e["lanes"]) if e.get("lanes", "").isdigit() else lanes
        elif kind == "run.stop":
            stops.append({"at": iso(at), "reason": e.get("reason")})
            stopped_at = at if stopped_at is None else stopped_at
        elif kind == "run.resume":
            resumes += 1
            if stopped_at is not None:
                stopped += at - stopped_at
                stopped_at = None
        elif kind == "run.wakeup":
            wakeups += 1
        elif kind == "run.end":
            end = at
        if s is None:
            continue
        if kind == "story.skipped":
            s["skipped"], s["reason"] = True, e.get("reason")
        elif kind == "story.wait":
            if s["_wait"] is None:
                s["_wait"] = (at, e.get("on", "?"))
        elif kind == "lane.assign":
            s["first_assign"] = at if s["first_assign"] is None else s["first_assign"]
            if s["_wait"] is not None:
                since, cause = s["_wait"]
                s["wait_seconds"] += at - since
                waits[cause] = waits.get(cause, 0) + at - since
                s["_wait"] = None
            held[f"{e.get('lane')}#{s['id']}"] = at
        elif kind == "lane.free":
            since = held.pop(f"{e.get('lane')}#{s['id']}", None)
            if since is not None:
                lane_seconds += at - since
        elif kind == "phase.start":
            session = e.get("session", f"#{s['id']}:{e.get('agent')}")
            if session in open_phases:
                if e.get("resume") == "yes":
                    continue  # a wake-up resumed a session whose report was lost: one phase, timed from its start
                anomalies.append(f"#{s['id']} {e.get('agent')} session {session} started twice without a phase.end")
            open_phases[session] = {"story": s, "since": at, "agent": e.get("agent"), "phase": e.get("phase"),
                                    "round": int(e["round"]) if e.get("round", "").isdigit() else None,
                                    "resume": e.get("resume") == "yes"}
            if e.get("phase") == "revise" and e.get("resume") != "yes":
                s["revises"] += 1
            if e.get("round", "").isdigit():
                s["review_rounds"] = max(s["review_rounds"], int(e["round"]))
            if e.get("agent") == "deployer" and s["_staged"] is not None:
                s["merge_queue_seconds"] += at - s["_staged"]
                s["_staged"] = None
        elif kind == "phase.end":
            session = e.get("session", f"#{s['id']}:{e.get('agent')}")
            phase = open_phases.pop(session, None)
            if phase is None:
                anomalies.append(f"#{s['id']} {e.get('agent')} session {session} ended without a phase.start")
                continue
            seconds = at - phase["since"]
            found = parse_findings(e.get("findings"), f"#{s['id']} {e.get('agent')} session {session}", anomalies)
            for category, number in found.items():
                s["findings"][category] = s["findings"].get(category, 0) + number
            s["phases"].append({"agent": phase["agent"], "phase": phase["phase"], "round": phase["round"],
                                "resume": phase["resume"], "started": iso(phase["since"]), "seconds": int(seconds),
                                "outcome": e.get("outcome"), "gate": e.get("gate"), "next": e.get("next"),
                                "findings": found})
            s["agent_seconds"][phase["agent"]] = s["agent_seconds"].get(phase["agent"], 0) + int(seconds)
        elif kind == "phase.note":
            if e.get("kind") not in NOTE_KINDS:
                anomalies.append(f"#{s['id']} {e.get('agent')} session {e.get('session')}: unknown note kind "
                                 f"{e.get('kind')}")
                continue
            s["notes"].append({"agent": e.get("agent"), "kind": e["kind"], "text": e.get("text")})
        elif kind == "gate.open":
            s["_gate"] = (at, e.get("type"))
        elif kind == "gate.answer":
            if s["_gate"] is None:
                anomalies.append(f"#{s['id']} gate.answer at {iso(at)} without a gate.open")
                continue
            since, kind_ = s["_gate"]
            s["gates"].append({"type": kind_, "decision": e.get("decision"), "seconds": int(at - since)})
            s["_gate"] = None
        elif kind == "merge.staged":
            s["_staged"] = at
            s["pr"] = e.get("pr") or s["pr"]
        elif kind == "merge.handoff":
            s["handoffs"].append(e.get("kind"))
        elif kind == "story.shipped":
            s["outcome"], s["closed_at"], s["qa_left"] = "shipped", at, e.get("qa_left")
            s["pr"] = e.get("pr") or s["pr"]
        elif kind == "story.verified":
            s["verified"] = {"env": e.get("env")}
            for key in ("pass", "fail", "not_verified"):
                count = e.get(key, "")
                if not count.isdigit():
                    anomalies.append(f"#{s['id']} story.verified: {key} {count or '-'} is not a number")
                s["verified"][key] = int(count) if count.isdigit() else 0
            s["qa_left"] = e.get("qa_left", s["qa_left"])
        elif kind == "story.dropped":
            s["outcome"], s["closed_at"], s["reason"] = "dropped", at, e.get("reason")

    for session, phase in open_phases.items():
        anomalies.append(f"#{phase['story']['id']} {phase['agent']} session {session} has no phase.end")
    finish = end if end is not None else last
    if stopped_at is not None and finish is not None:
        stopped += finish - stopped_at
    for since in held.values():
        lane_seconds += (finish or since) - since
    wall = (finish - start) if start is not None and finish is not None else 0
    active = wall - stopped

    rows = []
    for s in sorted(stories.values(), key=lambda item: item["id"]):
        outcome = s["outcome"] or ("skipped" if s["skipped"] and s["first_assign"] is None else "left")
        lead = None
        if s["first_assign"] is not None:
            lead = int((s["closed_at"] if s["closed_at"] is not None else finish) - s["first_assign"])
        rows.append({
            "id": s["id"], "outcome": outcome, "reason": s["reason"], "pr": s["pr"], "lead_seconds": lead,
            "agent_seconds": s["agent_seconds"], "gates": s["gates"], "wait_seconds": int(s["wait_seconds"]),
            "merge_queue_seconds": int(s["merge_queue_seconds"]), "review_rounds": s["review_rounds"],
            "revises": s["revises"], "handoffs": s["handoffs"], "qa_left": s["qa_left"],
            "verified": s["verified"], "notes": s["notes"],
            "findings": s["findings"], "phases": s["phases"],
        })

    agent_totals: dict[str, int] = {}
    for row in rows:
        for agent, seconds in row["agent_seconds"].items():
            agent_totals[agent] = agent_totals.get(agent, 0) + seconds
    notes: dict[str, int] = {}
    findings: dict[str, int] = {}
    for row in rows:
        for note in row["notes"]:
            notes[note["kind"]] = notes.get(note["kind"], 0) + 1
        for category, number in row["findings"].items():
            findings[category] = findings.get(category, 0) + number
    outcomes = {name: sum(1 for row in rows if row["outcome"] == name) for name in ("shipped", "dropped", "skipped", "left")}
    return {
        "sprint": sprint,
        "run": {
            "start": iso(start) if start is not None else None, "end": iso(end) if end is not None else None,
            "ended": end is not None, "wall_seconds": int(wall), "stopped_seconds": int(stopped),
            "active_seconds": int(active), "lanes": lanes,
            "lane_utilization": round(lane_seconds / (lanes * active), 4) if lanes and active > 0 else None,
            "stops": stops, "resumes": resumes, "wakeups": wakeups,
        },
        "counts": {
            "stories": outcomes,
            "gates": sum(len(row["gates"]) for row in rows),
            "revises": sum(row["revises"] for row in rows),
            "handoffs": sum(len(row["handoffs"]) for row in rows),
            "notes": dict(sorted(notes.items())),
            "findings": dict(sorted(findings.items())),
        },
        "time": {
            "agent_seconds": agent_totals,
            "gate_seconds": sum(g["seconds"] for row in rows for g in row["gates"]),
            "wait_seconds": {cause: int(seconds) for cause, seconds in sorted(waits.items())},
            "merge_queue_seconds": sum(row["merge_queue_seconds"] for row in rows),
        },
        "stories": rows,
        "anomalies": anomalies,
    }


def performance(m: dict) -> dict:
    """A sprint's comparable numbers: per shipped story, so sprints of different sizes compare."""
    shipped = [row for row in m["stories"] if row["outcome"] == "shipped"]
    count = len(shipped)
    values = {key: None for key, *_ in PERFORMANCE}
    values["shipped"] = count
    if not count:
        return values
    leads = [row["lead_seconds"] for row in shipped if row["lead_seconds"] is not None]

    def per_story(seconds: int) -> int:
        return int(round(seconds / count))

    values.update({
        "active_seconds_per_shipped": per_story(m["run"]["active_seconds"]),
        "lead_seconds_median": int(round(statistics.median(leads))) if leads else None,
        "agent_seconds_per_shipped": per_story(sum(sum(row["agent_seconds"].values()) for row in shipped)),
        "gate_seconds_per_shipped": per_story(sum(g["seconds"] for row in shipped for g in row["gates"])),
        "wait_seconds_per_shipped": per_story(sum(row["wait_seconds"] for row in shipped)),
        "merge_queue_seconds_per_shipped": per_story(sum(row["merge_queue_seconds"] for row in shipped)),
        "stopped_seconds_per_shipped": per_story(m["run"]["stopped_seconds"]),
        "review_rounds_per_shipped": round(sum(row["review_rounds"] for row in shipped) / count, 2),
        "revises_per_shipped": round(sum(row["revises"] for row in shipped) / count, 2),
        "handoffs_per_shipped": round(sum(len(row["handoffs"]) for row in shipped) / count, 2),
        "findings_per_shipped": round(sum(sum(row["findings"].values()) for row in shipped) / count, 2),
    })
    return values


def _read_metrics(folder: Path) -> dict | None:
    """A finished sprint's metrics: its metrics.json when present, else counted from its events.log."""
    path = folder / "metrics.json"
    if path.is_file():
        try:
            data = json.loads(path.read_text())
            if isinstance(data, dict) and isinstance(data.get("stories"), list) and isinstance(data.get("run"), dict):
                return data
        except (OSError, json.JSONDecodeError):
            pass
    log = folder / "events.log"
    if not log.is_file():
        return None
    events, _ = read_log(log.read_text().splitlines())
    return metrics(events, folder.resolve().name)


def _rounded_median(key: str, values: list) -> int | float | None:
    if not values:
        return None
    middle = statistics.median(values)
    if key.endswith("_seconds_per_shipped") or key == "lead_seconds_median":
        return int(round(middle))
    return round(middle, 2)


def comparison(current: dict, folder: Path) -> dict:
    """The current sprint against the previous 7 finished sprints beside it."""
    now = performance(current)
    previous = []
    parent = folder.resolve().parent
    if parent.is_dir():
        for path in sorted(parent.iterdir(), key=lambda item: item.name, reverse=True):
            if not path.is_dir() or path.name >= current["sprint"]:
                continue
            earlier = _read_metrics(path)
            if not earlier or not earlier.get("run", {}).get("ended"):
                continue
            previous.append({"sprint": path.name, **performance(earlier)})
            if len(previous) == 7:
                break
    previous.reverse()
    medians = {
        key: _rounded_median(key, [item[key] for item in previous if item[key] is not None])
        for key, *_ in PERFORMANCE
    }
    changes = {}
    improved = comparable = 0
    for key, _, _, higher_is_better in PERFORMANCE:
        current_value, median = now[key], medians[key]
        if current_value is None or median is None:
            changes[key] = None
            continue
        comparable += 1
        changes[key] = int(round((current_value - median) / median * 100)) if median else None
        if current_value != median and (current_value > median) == higher_is_better:
            improved += 1
    return {
        "sprint": current["sprint"],
        "previous": [item["sprint"] for item in previous],
        "sprints": previous,
        "current": now,
        "median": medians,
        "change_pct": changes,
        "improved": improved,
        "comparable": comparable,
    }


def duration(seconds: int | None) -> str:
    if seconds is None:
        return "—"
    hours, minutes = divmod(int(seconds) // 60, 60)
    return f"{hours}h {minutes:02d}m" if hours else f"{minutes}m"


def _value(value, kind: str) -> str:
    if value is None:
        return "—"
    if kind == "duration":
        return duration(value)
    if kind == "ratio":
        return f"{value:g}"
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


def _change(percent: int | None) -> str:
    if percent is None:
        return "—"
    return "0%" if percent == 0 else f"{percent:+d}%"


def comparison_summary(c: dict) -> list[str]:
    previous = c["previous"]
    lines = ["", "## Against the past 7 sprints", ""]
    if previous:
        names = ", ".join(f"`{name}`" for name in previous)
        noun = "sprint" if len(previous) == 1 else "sprints"
        lines += [
            f"Compared with the previous {len(previous)} finished {noun}: {names}.",
            "The median is the baseline; lower is better except shipped stories.",
        ]
    else:
        lines.append("No earlier finished sprint to compare beside this one.")
    median_label = f"Past {len(previous)} median" if previous else "Past 7 median"
    lines += ["", f"| Metric | This sprint | {median_label} | Change |", "|---|---|---|---|"]
    for key, label, kind, _ in PERFORMANCE:
        earlier = c["median"][key] if previous else None
        lines.append(
            f"| {label} | {_value(c['current'][key], kind)} | {_value(earlier, kind)} | "
            f"{_change(c['change_pct'][key] if previous else None)} |"
        )
    if previous:
        lines += ["", f"Improved {c['improved']} of {c['comparable']} metrics against the median."]
    lines += ["", "| Sprint | Shipped | " + " | ".join(label for _, label, _ in HISTORY) + " |",
              "|---|---|" + "---|" * len(HISTORY)]
    rows = c["sprints"] + [{"sprint": c["sprint"], **c["current"]}]
    for row in rows:
        cells = [row["sprint"], _value(row["shipped"], "count")]
        cells += [_value(row[key], kind) for key, _, kind in HISTORY]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def summary(m: dict, bad: list[int]) -> str:
    run = m["run"]
    use = f"{run['lane_utilization']:.0%}" if run["lane_utilization"] is not None else "—"
    lines = [
        f"# {m['sprint']}" + ("" if run["ended"] else " (no run.end: the run did not finish)"),
        "",
        f"Wall {duration(run['wall_seconds'])}, stopped {duration(run['stopped_seconds'])}, active "
        f"{duration(run['active_seconds'])}; {run['lanes'] or '?'} lanes, {use} used; {len(run['stops'])} stops, "
        f"{run['resumes']} resumes, {run['wakeups']} wake-ups.",
        "Stories: " + ", ".join(f"{n} {k}" for k, n in m["counts"]["stories"].items()) + "; "
        f"{m['counts']['gates']} gates, {m['counts']['revises']} plan revisions, {m['counts']['handoffs']} handoffs.",
        "Agents: " + (", ".join(f"{a} {duration(s)}" for a, s in sorted(m["time"]["agent_seconds"].items())) or "—")
        + f"; your gates {duration(m['time']['gate_seconds'])}; merge queue {duration(m['time']['merge_queue_seconds'])}"
        + "; waits " + (", ".join(f"{c} {duration(s)}" for c, s in m["time"]["wait_seconds"].items()) or "none") + ".",
        "Findings: " + (", ".join(f"{c} {n}" for c, n in m["counts"]["findings"].items()) or "none")
        + "; notes: " + (", ".join(f"{k} {n}" for k, n in m["counts"]["notes"].items()) or "none") + ".",
        "",
        "| Story | Outcome | Lead | Agents | Gates | Wait | Rounds | Revisions | Handoffs | Findings | Notes |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in m["stories"]:
        lines.append(
            f"| #{row['id']} | {row['outcome']} | {duration(row['lead_seconds'])} | "
            f"{duration(sum(row['agent_seconds'].values()))} | {duration(sum(g['seconds'] for g in row['gates']))} | "
            f"{duration(row['wait_seconds'])} | {row['review_rounds']} | {row['revises']} | {len(row['handoffs'])} | "
            f"{sum(row['findings'].values())} | {len(row['notes'])} |")
    if m.get("comparison"):
        lines += comparison_summary(m["comparison"])
    if m["anomalies"] or bad:
        lines += ["", "Anomalies: " + "; ".join(m["anomalies"] + [f"line {n} is not an event" for n in bad])]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    folder = Path(argv[0])
    log = folder / "events.log"
    if not log.is_file():
        print(f"sprint-retro: no events.log in {folder}", file=sys.stderr)
        return 1
    events, bad = read_log(log.read_text().splitlines())
    result = metrics(events, folder.resolve().name)
    result["unparsed_lines"] = bad
    result["comparison"] = comparison(result, folder)
    (folder / "metrics.json").write_text(json.dumps(result, indent=2) + "\n")
    print(summary(result, bad), end="")
    print(f"\n{folder / 'metrics.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
