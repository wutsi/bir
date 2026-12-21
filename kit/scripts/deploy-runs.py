"""Wait for the deployment a merge started, restart a failed run within its cap, and print one verdict line.

    python3 ~/.bir/kit/scripts/deploy-runs.py watch --sha <merge-sha> --pr <pr-number> --footer <attribution footer>
        [--workflows <path>,<path>] [--restarts 2] [--tries 10] [--interval 15] [--max-wait 120]

It lists the runs `--tries` times, `--interval` seconds apart, and polls a run or waits before a rerun at twice that.
A run, its restarts included, is waited on for at most `--max-wait` minutes: one still not done (a deployment waiting
for a manual approval, a `gh run view` that keeps failing) is reported `red <url> timeout`.

Run it in the repository's clone: `gh` resolves `{owner}/{repo}` from it. The deployment is the set of GitHub Actions
runs the merge commit started, filtered to `--workflows` when given (the profile's `deployment.workflows`). The last
line of stdout is the verdict, and the exit code matches it:

- `green <url>@<attempt> …` (0): every selected run succeeded.
- `none` (0): the merge started no selected run.
- `red <url> <conclusion> attempt=<n> restarts=<k>` (1): a run is still red at its cap, ended another way
  (`cancelled`, `startup_failure`, …), its rerun was refused (`rerun-refused`, the reason on stderr), or it did not
  finish within `--max-wait` (`timeout`).
- `unstable` (2): the set of runs was still changing after the last try.
- `blocked comment-failed <url>` (3): the restart comment could not be posted.

A `failure` or `timed_out` run is rerun whole (never `--failed`) while its own `run_attempt` is at most `--restarts`,
so a human's earlier rerun counts. Each rerun posts one PR comment naming the attempt and the previous conclusion,
with no `NEXT:` line. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time

RESTARTABLE = {"failure", "timed_out"}


class TimedOut(Exception):
    """The run did not finish within --max-wait."""


def gh(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], capture_output=True, text=True)


def list_runs(sha: str, workflows: list[str]) -> list[dict] | None:
    result = gh("api", f"repos/{{owner}}/{{repo}}/actions/runs?head_sha={sha}&per_page=100")
    if result.returncode:
        return None
    try:
        runs = json.loads(result.stdout)["workflow_runs"]
    except (ValueError, KeyError):
        return None
    return [run for run in runs if not workflows or run["path"] in workflows]


def settle(sha: str, workflows: list[str], tries: int, interval: float) -> list[dict] | None:
    """The selected runs once two polls in a row agree and every configured workflow has appeared."""
    previous = None
    for attempt in range(tries):
        if attempt:
            time.sleep(interval)
        runs = list_runs(sha, workflows)
        if runs is None:
            continue
        ids = sorted(run["id"] for run in runs)
        complete = all(any(run["path"] == path for run in runs) for path in workflows)
        if ids == previous and complete:
            return runs
        previous = ids
    return None


def view(run_id: int, interval: float, deadline: float) -> dict:
    while True:
        result = gh("run", "view", str(run_id), "--json", "status,conclusion,attempt")
        if not result.returncode:
            try:
                state = json.loads(result.stdout)
            except ValueError:
                state = {}
            if state.get("status") == "completed":
                return state
        if time.monotonic() >= deadline:
            raise TimedOut
        time.sleep(interval)


def wait_for_attempt(run_id: int, attempt: int, interval: float, deadline: float) -> dict:
    while True:
        state = view(run_id, interval, deadline)
        if state["attempt"] == attempt:
            return state
        if time.monotonic() >= deadline:
            raise TimedOut
        time.sleep(interval)


def follow(run: dict, args) -> tuple[int, str]:
    url = run["html_url"]
    attempt, status, conclusion = run["run_attempt"], run["status"], run["conclusion"]
    restarts = 0
    poll = args.interval * 2
    deadline = time.monotonic() + args.max_wait * 60
    try:
        if status != "completed":
            state = view(run["id"], poll, deadline)
            attempt, conclusion = state["attempt"], state["conclusion"]
        return restart_until_done(run, args, url, attempt, conclusion, poll, deadline)
    except TimedOut:
        return 1, f"red {url} timeout attempt={attempt} restarts={restarts}"


def restart_until_done(run: dict, args, url: str, attempt: int, conclusion: str, poll: float,
                       deadline: float) -> tuple[int, str]:
    restarts = 0
    while True:
        if conclusion == "success":
            return 0, f"{url}@{attempt}"
        if conclusion not in RESTARTABLE or attempt > args.restarts:
            return 1, f"red {url} {conclusion} attempt={attempt} restarts={restarts}"
        time.sleep(poll)
        rerun = gh("run", "rerun", str(run["id"]))
        if rerun.returncode:
            print(f"rerun refused for {url}: {rerun.stderr.strip()}", file=sys.stderr)
            return 1, f"red {url} rerun-refused attempt={attempt} restarts={restarts}"
        restarts += 1
        cap = args.restarts + 1
        body = (f"Deployment run {run['name']} ended `{conclusion}`: restarted, attempt {attempt + 1}/{cap}.\n"
                f"{url}\n\n{args.footer}")
        if gh("pr", "comment", str(args.pr), "--body", body).returncode:
            return 3, f"blocked comment-failed {url}"
        try:
            state = wait_for_attempt(run["id"], attempt + 1, poll, deadline)
        except TimedOut:
            return 1, f"red {url} timeout attempt={attempt + 1} restarts={restarts}"
        attempt, conclusion = state["attempt"], state["conclusion"]


def watch(args) -> int:
    workflows = [path for path in (args.workflows or "").split(",") if path]
    runs = settle(args.sha, workflows, args.tries, args.interval)
    if runs is None:
        print("unstable")
        return 2
    if not runs:
        print("none")
        return 0
    green = []
    for run in runs:
        code, line = follow(run, args)
        if code:
            print(line)
            return code
        green.append(line)
    print("green " + " ".join(green))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    w = sub.add_parser("watch")
    w.add_argument("--sha", required=True)
    w.add_argument("--pr", required=True)
    w.add_argument("--footer", required=True)
    w.add_argument("--workflows", default="")
    w.add_argument("--restarts", type=int, default=2)
    w.add_argument("--tries", type=int, default=10)
    w.add_argument("--interval", type=float, default=15)
    w.add_argument("--max-wait", type=float, default=120, help="minutes to wait for one run, its restarts included")
    return watch(parser.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
