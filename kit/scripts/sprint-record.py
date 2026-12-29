"""A sprint's records, for an orchestrator that may name no path, remote or repository.

    python3 ~/.bir/kit/scripts/sprint-record.py ready
    python3 ~/.bir/kit/scripts/sprint-record.py list
    python3 ~/.bir/kit/scripts/sprint-record.py compare <sprint>
    python3 ~/.bir/kit/scripts/sprint-record.py fetch <sprint>
    python3 ~/.bir/kit/scripts/sprint-record.py publish <sprint> --trailer <text>

Run it in the repository's clone. `<sprint>` is the sprint's id, `YYYY-MM-DD-<slug>`. It reaches the sprint's folder,
`.bir/sprints/<sprint>/`, here and on the `bir` branch, and no other record.

- `ready`: `<id>\\t<title>` for each Ready issue on the board.
- `list`: `<sprint>\\t<here|published|both>\\t<finished|unfinished|no log>`, by id. `events.log` of a finished sprint has
  `run.end`, here or published.
- `compare`: `same`, `here` or `published`: the side whose `events.log` has more lines.
- `fetch` and `publish`: as record.py does them. `publish` refuses a symlink in the folder or on its path.

It exits 1 with `sprint-record: <reason>` when it refuses. Standard library only.
"""

from __future__ import annotations

import argparse
import importlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
record = importlib.import_module("record")
sprint = importlib.import_module("sprint")

SPRINTS = ".bir/sprints"
SPRINT_ID = r"\d{4}-\d{2}-\d{2}-[a-z0-9-]+"
LOG = "events.log"
RUN_END = re.compile(rb'^\S+ event="run\.end"', re.M)  # at the line's start: a value may quote it


def repo() -> str:
    return sprint.ship.run("gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner").strip()


def local_logs(root: Path) -> dict[str, bytes | None]:
    """Each sprint folder here, with its events log, or None."""
    logs = {}
    for folder in (root / SPRINTS).glob("*"):
        if folder.is_dir() and re.fullmatch(SPRINT_ID, folder.name):
            log = folder / LOG
            logs[folder.name] = log.read_bytes() if log.is_file() else None
    return logs


def published_logs(remote: str) -> dict[str, bytes | None]:
    """Each sprint folder on the bir branch, with its events log, or None. No branch: no sprint."""
    logs: dict[str, bytes | None] = {}
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        for _, blob, path in record._entries(work, record._fetch(work, remote)):
            found = re.fullmatch(f"{re.escape(SPRINTS)}/({SPRINT_ID})/(.+)", path)
            if not found:
                continue
            logs.setdefault(found[1], None)
            if found[2] == LOG:
                logs[found[1]] = subprocess.run(["git", "cat-file", "blob", blob], cwd=work, capture_output=True,
                                                check=True).stdout
    return logs


def ready(root: Path) -> None:
    profile = sprint.ship.load_profile(root)
    path = sprint.ship.run("bash", str(SCRIPTS / "gh-board.sh"), "snapshot", profile["tracker.project"]).strip()
    for item in json.loads(Path(path.splitlines()[-1]).read_text())["items"]:
        if item["content"]["type"] == "Issue" and item["status"] == profile["tracker.statuses.ready"]:
            print(f"{item['content']['number']}\t{item['title']}")


def list_sprints(root: Path, remote: str) -> None:
    here, published = local_logs(root), published_logs(remote)
    for name in sorted({*here, *published}):
        where = "both" if name in here and name in published else "here" if name in here else "published"
        logs = [log for log in (here.get(name), published.get(name)) if log is not None]
        state = "no log" if not logs else "finished" if any(RUN_END.search(log) for log in logs) else "unfinished"
        print(f"{name}\t{where}\t{state}")


def compare(root: Path, remote: str, name: str) -> None:
    here, published = (len((logs.get(name) or b"").splitlines())
                       for logs in (local_logs(root), published_logs(remote)))
    print("same" if here == published else "here" if here > published else "published")


def refuse_symlinks(root: Path, folder: str) -> None:
    """A symlink could publish a file from outside the sprint's folder."""
    path = root / folder
    for entry in (path.parents[1], path.parent, path, *sorted(path.rglob("*"))):
        if entry.is_symlink():
            raise record.RecordError(f"{entry} is a symlink: nothing is published through one")


def main(argv: list[str], remote: str | None = None) -> int:
    """`remote` replaces the repository's URL in the tests: the command line has no option for it."""
    parser = argparse.ArgumentParser(description="A sprint's records.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("ready", "list", "compare", "fetch", "publish"):
        command = sub.add_parser(name, allow_abbrev=False)
        if name in ("compare", "fetch", "publish"):
            command.add_argument("sprint")
        if name == "publish":
            command.add_argument("--trailer", required=True, help="the commit trailers the harness reference defines")
    args = parser.parse_args(argv)
    try:
        if "sprint" in args and not re.fullmatch(SPRINT_ID, args.sprint):
            raise record.RecordError(f"not a sprint id (YYYY-MM-DD-<slug>): {args.sprint!r}")
        root = sprint.repository()[0]
        if args.command == "ready":
            ready(root)
            return 0
        name = repo()
        url = remote or f"https://github.com/{name}.git"
        if args.command == "list":
            list_sprints(root, url)
        elif args.command == "compare":
            compare(root, url, args.sprint)
        else:
            values = {"repo": name, "remote": url, "root": str(root)}
            folder = f"{SPRINTS}/{args.sprint}"
            if args.command == "fetch":
                return record.fetch(argparse.Namespace(path=folder, **values))
            refuse_symlinks(root, folder)
            return record.publish(argparse.Namespace(path=[folder], message=f"sprint: {args.sprint}",
                                                     trailer=args.trailer, **values))
    except (record.RecordError, sprint.ship.ReadError, subprocess.CalledProcessError,  # the third: git cat-file
            OSError, ValueError, KeyError) as error:  # a bad snapshot
        print(f"sprint-record: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
