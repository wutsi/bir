"""The sprint record: publish a sprint folder to the repository's `bir` branch, and fetch it back.

Usage:
    python3 ~/.bir/kit/scripts/sprint.py publish --dir .bir/sprints/<id> --repo OWNER/NAME [--trailer T] [--remote URL]
    python3 ~/.bir/kit/scripts/sprint.py fetch --id <id> --repo OWNER/NAME [--into .bir/sprints] [--remote URL]
    python3 ~/.bir/kit/scripts/sprint.py list --repo OWNER/NAME [--remote URL]

A sprint folder, `.bir/sprints/<id>/` with `<id>` as `YYYY-MM-DD-<slug>`, holds the run file (`run.md`), the events
log (`events.log`) and whatever a retro adds beside them. The working copy is local and ignored by git. `publish` copies
it to `sprints/<id>/` on the `bir` branch (BRANCH): an orphan branch, never merged, that holds bir's durable records.
Every publish is one new commit on the branch's tip. Nothing is ever force-pushed, so the branch's history only grows.
Each commit carries a `Bir-Record:` trailer, and a `bir` branch whose tip has none is someone else's and is never
written. `fetch` restores a published folder that is missing on this machine, such as a sprint stopped on another
one. It never overwrites a local folder. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BRANCH = "bir"  # bir's durable records: an orphan branch of the code repository, never merged, never rewritten
PREFIX = "sprints"
RECORD_TRAILER = "Bir-Record:"
SPRINT_ID = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9-]*$")


class SprintError(Exception):
    pass


def _git(work: Path, *args: str, env: dict | None = None, check: bool = True,
         stdin: str | None = None) -> subprocess.CompletedProcess:
    result = subprocess.run(["git", *args], cwd=work, capture_output=True, text=True, input=stdin,
                            env={**os.environ, **(env or {})})
    if check and result.returncode:
        raise SprintError(f"git {' '.join(args[:2])} failed: {result.stderr.strip()}")
    return result


def _remote(args) -> str:
    return args.remote or f"https://github.com/{args.repo}.git"


def _fetch(work: Path, remote: str) -> str | None:
    """A scratch bare repository holding the branch's tip, or None when the branch does not exist yet."""
    _git(work, "init", "--quiet", "--bare")
    if not _git(work, "ls-remote", "--heads", remote, BRANCH).stdout.strip():
        return None
    _git(work, "fetch", "--quiet", "--depth=1", remote, f"refs/heads/{BRANCH}")
    return _git(work, "rev-parse", "FETCH_HEAD").stdout.strip()


def _owned(work: Path, tip: str | None) -> None:
    if tip and RECORD_TRAILER not in _git(work, "log", "-1", "--format=%B", tip).stdout:
        raise SprintError(f"{BRANCH} exists and was not written by bir (no {RECORD_TRAILER!r} trailer on its tip): "
                          "move or rename that branch, then publish again")


def _entries(work: Path, tip: str | None) -> list[tuple[str, str, str]]:
    """(mode, blob, path) of every file on the tip."""
    if not tip:
        return []
    entries = []
    for line in _git(work, "ls-tree", "-r", tip).stdout.splitlines():
        meta, path = line.split("\t", 1)
        mode, _, blob = meta.split()
        entries.append((mode, blob, path))
    return entries


def _identity() -> dict:
    env = {}
    for key, var in (("user.name", "GIT_AUTHOR_NAME"), ("user.email", "GIT_AUTHOR_EMAIL")):
        value = subprocess.run(["git", "config", key], capture_output=True, text=True).stdout.strip()
        if value:
            env[var] = value
            env[var.replace("AUTHOR", "COMMITTER")] = value
    return env


def _commit(work: Path, entries: list[tuple[str, str, str]], parent: str | None, message: str) -> str:
    """A commit of exactly these files, built in a scratch index: no checkout, no work tree."""
    env = {**_identity(), "GIT_INDEX_FILE": str(work / "sprint.index")}
    (work / "sprint.index").unlink(missing_ok=True)
    _git(work, "read-tree", "--empty", env=env)
    if entries:
        _git(work, "update-index", "--index-info", env=env,
             stdin="".join(f"{mode} {blob}\t{path}\n" for mode, blob, path in entries))
    tree = _git(work, "write-tree", env=env).stdout.strip()
    return _git(work, "commit-tree", tree, *(["-p", parent] if parent else []), "-m", message, env=env).stdout.strip()


def _sprint_id(value: str) -> str:
    if not SPRINT_ID.match(value):
        raise SprintError(f"not a sprint id (YYYY-MM-DD-<slug>, lower case): {value}")
    return value


def publish(args) -> int:
    folder = Path(args.dir).resolve()
    if not folder.is_dir():
        raise SprintError(f"no such sprint folder: {folder}")
    sprint = _sprint_id(folder.name)
    files = sorted(p for p in folder.iterdir() if p.is_file() and not p.name.startswith("."))
    if not files:
        raise SprintError(f"{folder} holds no file to publish")
    prefix = f"{PREFIX}/{sprint}"
    remote = _remote(args)
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        for attempt in (1, 2):  # a publish racing another one is retried once, on the new tip
            tip = _fetch(work, remote)
            _owned(work, tip)
            entries = [e for e in _entries(work, tip) if not e[2].startswith(prefix + "/")]
            for file in files:
                blob = _git(work, "hash-object", "-w", str(file)).stdout.strip()
                entries.append(("100644", blob, f"{prefix}/{file.name}"))
            trailers = "\n".join(t for t in (f"{RECORD_TRAILER} {prefix}", args.trailer) if t)
            commit = _commit(work, entries, tip, f"sprint: {sprint}\n\n{trailers}")
            pushed = _git(work, "push", "--quiet", remote, f"{commit}:refs/heads/{BRANCH}", check=False)
            if not pushed.returncode:
                break
            if attempt == 2:
                raise SprintError(f"push to {BRANCH} refused: {pushed.stderr.strip()}")
    print(f"https://github.com/{args.repo}/tree/{BRANCH}/{prefix}")
    return 0


def fetch(args) -> int:
    sprint = _sprint_id(args.id)
    target = Path(args.into).resolve() / sprint
    if target.exists():
        raise SprintError(f"{target} exists: a local sprint folder is never overwritten")
    prefix = f"{PREFIX}/{sprint}/"
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        tip = _fetch(work, _remote(args))
        files = [(blob, path[len(prefix):]) for _, blob, path in _entries(work, tip) if path.startswith(prefix)]
        if not files:
            raise SprintError(f"{sprint} is not published on {BRANCH}")
        target.mkdir(parents=True)
        for blob, name in files:
            data = subprocess.run(["git", "cat-file", "blob", blob], cwd=work, capture_output=True, check=True).stdout
            (target / name).write_bytes(data)
    print(target)
    return 0


def list_sprints(args) -> int:
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        paths = [path for _, _, path in _entries(work, _fetch(work, _remote(args)))]
    sprints = sorted({p.split("/")[1] for p in paths if p.startswith(PREFIX + "/") and p.count("/") >= 2})
    print(json.dumps(sprints))
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="The sprint record on the bir branch.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("publish", "fetch", "list"):
        command = sub.add_parser(name)
        command.add_argument("--repo", required=True)
        command.add_argument("--remote")
        if name == "publish":
            command.add_argument("--dir", required=True)
            command.add_argument("--trailer", help="the commit trailers the harness reference defines")
        if name == "fetch":
            command.add_argument("--id", required=True)
            command.add_argument("--into", default=".bir/sprints")
    args = parser.parse_args(argv)
    handlers = {"publish": publish, "fetch": fetch, "list": list_sprints}
    try:
        return handlers[args.command](args)
    except SprintError as error:
        print(f"sprint: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
