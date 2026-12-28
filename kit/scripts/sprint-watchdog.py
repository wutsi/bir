"""Keep a sprint's phase deadlines, read their progress from git, and say what each phase past its deadline needs.

    python3 ~/.bir/kit/scripts/sprint-watchdog.py start <sprint> <story> --agent <a> --session <s> \
        [--branch <b>] [--worktree <path>] [--minutes 15]
    python3 ~/.bir/kit/scripts/sprint-watchdog.py end <sprint> <story>
    python3 ~/.bir/kit/scripts/sprint-watchdog.py check <sprint> [--status <story>=running|finished|unknown …]
    python3 ~/.bir/kit/scripts/sprint-watchdog.py reset <sprint>

Run it in the repository's clone. `<sprint>` is the sprint's id or folder. A phase is one story's agent session in
flight: `start` it at its `phase.start` (a resume included), `end` it when its report arrives or its gate opens. The
deadlines live in the clone's git directory, never in the sprint folder: a re-run `reset`s and starts its phases
afresh.

`check` looks at every phase whose deadline has passed. `--status` is the harness's own word on the session
(`~/.bir/kit/references/harnesses.md`, *Liveness*); a story it does not name is `unknown`. A sign of progress is a new
commit on the phase's branch or a change in its worktree since its last deadline. One line per phase past due:

- `<story> resume <agent> <session>`: it finished without a report, or nothing says it is running and it was silent for
  two deadlines in a row on the branch or worktree it was started with. Its deadline starts again.
- `<story> stuck <agent> <session>`: silent for two deadlines in a row, and it is running, or it has no branch or
  worktree to watch (a reviewer, a deployer or an analyst changes nothing git can see, so its silence
  says nothing). Show it to the user; never resume it.
- `<story> alive <agent> <session>`: it moved since its last deadline.
- `<story> wait <agent> <session>`: silent for one deadline. Nothing to do yet.

Every command ends with `alarm <seconds>` (the earliest deadline from now, at least 60) or `alarm none`. `--now <epoch>`
is for tests. Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

STATUSES = {"running", "finished", "unknown"}


def git(*args: str, cwd: str | None = None) -> str | None:
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return None if result.returncode else result.stdout


def state_path(sprint: str, common: str | None = None) -> Path:
    common = common or git("rev-parse", "--path-format=absolute", "--git-common-dir")
    if common is None:
        sys.exit("sprint-watchdog: run it in the repository's clone")
    return Path(common.strip()) / f"bir-watchdog-{Path(sprint).name}.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def save(path: Path, phases: dict) -> None:
    path.write_text(json.dumps(phases, indent=2, sort_keys=True))


def fingerprint(branch: str, worktree: str) -> str:
    """What changes when the phase works: its branch's commit, and its worktree's uncommitted state."""
    parts = [(git("rev-parse", "--verify", "-q", f"refs/heads/{branch}") or "") if branch else ""]
    if worktree and Path(worktree).is_dir():
        parts.append(git("status", "--porcelain", "-uall", cwd=worktree) or "")
        parts.append(git("diff", "HEAD", cwd=worktree) or "")
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()


def alarm(phases: dict, now: float) -> str:
    if not phases:
        return "alarm none"
    return f"alarm {max(60, int(min(p['deadline'] for p in phases.values()) - now))}"


def main(argv: list[str] | None = None, path: Path | None = None) -> int:
    """`path` is the deadlines' file, when the caller knows it."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    start = sub.add_parser("start")
    start.add_argument("sprint")
    start.add_argument("story")
    start.add_argument("--agent", required=True)
    start.add_argument("--session", required=True)
    start.add_argument("--branch", default="")
    start.add_argument("--worktree", default="")
    start.add_argument("--minutes", type=float, default=15)
    end = sub.add_parser("end")
    end.add_argument("sprint")
    end.add_argument("story")
    check = sub.add_parser("check")
    check.add_argument("sprint")
    check.add_argument("--status", action="append", default=[])
    reset = sub.add_parser("reset")
    reset.add_argument("sprint")
    for command in (start, end, check, reset):
        command.add_argument("--now", type=float, default=None)
    args = parser.parse_args(argv)

    now = time.time() if args.now is None else args.now
    path = path or state_path(args.sprint)
    phases = {} if args.command == "reset" else load(path)

    if args.command == "start":
        phases[args.story.lstrip("#")] = {
            "agent": args.agent, "session": args.session, "branch": args.branch, "worktree": args.worktree,
            "seconds": args.minutes * 60, "deadline": now + args.minutes * 60, "silent": 0,
            "fingerprint": fingerprint(args.branch, args.worktree),
        }
    elif args.command == "end":
        phases.pop(args.story.lstrip("#"), None)
    elif args.command == "check":
        statuses = {}
        for item in args.status:
            story, _, status = item.partition("=")
            if status not in STATUSES:
                parser.error(f"--status {item}: use <story>=running|finished|unknown")
            statuses[story.lstrip("#")] = status
        for story, phase in sorted(phases.items()):
            if phase["deadline"] > now:
                continue
            status = statuses.get(story, "unknown")
            current = fingerprint(phase["branch"], phase["worktree"])
            moved = current != phase["fingerprint"]
            phase["fingerprint"] = current
            phase["deadline"] = now + phase["seconds"]
            if status == "finished":
                verdict, phase["silent"] = "resume", 0
            elif moved:
                verdict, phase["silent"] = "alive", 0
            else:
                phase["silent"] += 1
                if phase["silent"] < 2:
                    verdict = "wait"
                elif status == "running" or not (phase["branch"] or phase["worktree"]):
                    verdict = "stuck"
                else:
                    verdict, phase["silent"] = "resume", 0
            print(f"{story} {verdict} {phase['agent']} {phase['session']}")

    save(path, phases)
    print(alarm(phases, now))
    return 0


if __name__ == "__main__":
    sys.exit(main())
