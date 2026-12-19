"""bir's records on the repository's `bir` branch: publish a `.bir/` path there, fetch it back, list a folder.

Usage:
    python3 ~/.bir/kit/scripts/record.py publish --path .bir/<path> [--path …] --repo OWNER/NAME
                                                [--message M] [--trailer T] [--remote URL] [--root DIR]
    python3 ~/.bir/kit/scripts/record.py fetch --path .bir/<path> --repo OWNER/NAME [--remote URL] [--root DIR]
    python3 ~/.bir/kit/scripts/record.py list --path .bir/<folder> --repo OWNER/NAME [--remote URL]

A record has the same path everywhere. It sits under `.bir/` in a checkout, where `.bir/` is ignored on the code's
branches, and at that same path on the `bir` branch (BRANCH): an orphan branch, never merged and never rewritten.
Examples are a sprint's `.bir/sprints/<id>/`, a plan, a PRD and a demo run's `.bir/demos/<story>/<target>/<run>/`.
`--root` is the checkout the path is relative to (default: the current directory).

`publish` writes each path as it stands locally, a file or a folder (recursively, dotfiles left out), in one new commit
on the branch's tip. A folder replaces its copy on the branch, so a file removed locally leaves the branch too. Every
other path is untouched. Nothing is ever force-pushed. A publish that races another is retried once on the new tip.
Each commit carries a `Bir-Record:` trailer naming its paths. A `bir` branch whose tip has none is someone else's and
is never written. A demo is published one run at a time, and its run replaces the earlier run of its story and
target: the branch's tip keeps one run per story and target, its history keeps them all.

`fetch` restores a published file or folder that is missing locally, and never overwrites one. `list` prints the
names directly under a published folder, as JSON. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import posixpath
import subprocess
import sys
import tempfile
from pathlib import Path

BRANCH = "bir"  # bir's records: an orphan branch of the code repository, never merged, never rewritten
ROOT = ".bir"
DEMOS = ".bir/demos"  # a demo run, `.bir/demos/<story>/<target>/<run>`, replaces its story and target's older run
RECORD_TRAILER = "Bir-Record:"


class RecordError(Exception):
    pass


def _git(work: Path, *args: str, env: dict | None = None, check: bool = True,
         stdin: str | None = None) -> subprocess.CompletedProcess:
    result = subprocess.run(["git", *args], cwd=work, capture_output=True, text=True, input=stdin,
                            env={**os.environ, **(env or {})})
    if check and result.returncode:
        raise RecordError(f"git {' '.join(args[:2])} failed: {result.stderr.strip()}")
    return result


def _under(path: str, prefix: str) -> bool:
    return path == prefix or path.startswith(prefix + "/")


def _replaced(path: str) -> str:
    """What a publish of the path replaces on the branch: the path itself, or for a demo run its story and target."""
    return posixpath.dirname(path) if _under(path, DEMOS) else path


def _remote(args) -> str:
    return args.remote or f"https://github.com/{args.repo}.git"


def record_path(value: str) -> str:
    """A normalized `.bir/…` path: inside `.bir/`, never `.bir/` itself, never escaping with `..`; under `.bir/demos/`,
    exactly one run folder."""
    path = posixpath.normpath(value.replace("\\", "/")).rstrip("/")
    if path.startswith("./"):
        path = path[2:]
    if path == ROOT or not path.startswith(ROOT + "/") or ".." in path.split("/"):
        raise RecordError(f"not a record path (a path under {ROOT}/): {value}")
    if _under(path, DEMOS) and len(path.split("/")) != 5:
        raise RecordError(f"{path} is not one demo run: publish {DEMOS}/<story>/<target>/<run>")
    return path


def _fetch(work: Path, remote: str) -> str | None:
    """A scratch bare repository holding the branch's tip, or None when the branch does not exist yet."""
    _git(work, "init", "--quiet", "--bare")
    if not _git(work, "ls-remote", "--heads", remote, BRANCH).stdout.strip():
        return None
    _git(work, "fetch", "--quiet", "--depth=1", remote, f"refs/heads/{BRANCH}")
    return _git(work, "rev-parse", "FETCH_HEAD").stdout.strip()


def _owned(work: Path, tip: str | None) -> None:
    if tip and RECORD_TRAILER not in _git(work, "log", "-1", "--format=%B", tip).stdout:
        raise RecordError(f"{BRANCH} exists and was not written by bir (no {RECORD_TRAILER!r} trailer on its tip): "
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
    env = {**_identity(), "GIT_INDEX_FILE": str(work / "record.index")}
    (work / "record.index").unlink(missing_ok=True)
    _git(work, "read-tree", "--empty", env=env)
    if entries:
        _git(work, "update-index", "--index-info", env=env,
             stdin="".join(f"{mode} {blob}\t{path}\n" for mode, blob, path in entries))
    tree = _git(work, "write-tree", env=env).stdout.strip()
    return _git(work, "commit-tree", tree, *(["-p", parent] if parent else []), "-m", message, env=env).stdout.strip()


def _local_files(root: Path, path: str) -> list[tuple[Path, str]]:
    """(local file, branch path) for a record path: the file itself, or every file under the folder."""
    local = root / path
    if local.is_file():
        return [(local, path)]
    if not local.is_dir():
        raise RecordError(f"no such file or folder: {local}")
    files = []
    for file in sorted(local.rglob("*")):
        relative = file.relative_to(local).parts
        if file.is_file() and not any(part.startswith(".") for part in relative):
            files.append((file, f"{path}/{'/'.join(relative)}"))
    if not files:
        raise RecordError(f"{local} holds no file to publish")
    return files


def publish(args) -> int:
    root = Path(args.root or ".").resolve()
    paths = sorted({record_path(p) for p in args.path})
    files = [pair for path in paths for pair in _local_files(root, path)]
    trailers = "\n".join([f"{RECORD_TRAILER} {', '.join(paths)}"] + ([args.trailer] if args.trailer else []))
    message = f"{args.message or 'record: ' + ', '.join(paths)}\n\n{trailers}"
    remote = _remote(args)
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        for attempt in (1, 2):
            tip = _fetch(work, remote)
            _owned(work, tip)
            entries = [e for e in _entries(work, tip) if not any(_under(e[2], _replaced(p)) for p in paths)]
            for file, target in files:
                blob = _git(work, "hash-object", "-w", str(file)).stdout.strip()
                entries.append(("100644", blob, target))
            commit = _commit(work, entries, tip, message)
            pushed = _git(work, "push", "--quiet", remote, f"{commit}:refs/heads/{BRANCH}", check=False)
            if not pushed.returncode:
                break
            if attempt == 2:
                raise RecordError(f"push to {BRANCH} refused: {pushed.stderr.strip()}")
    for path in paths:
        print(f"https://github.com/{args.repo}/tree/{BRANCH}/{path}")
    return 0


def fetch(args) -> int:
    root = Path(args.root or ".").resolve()
    path = record_path(args.path)
    if (root / path).exists():
        raise RecordError(f"{root / path} exists: a local record is never overwritten")
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        tip = _fetch(work, _remote(args))
        files = [(blob, p) for _, blob, p in _entries(work, tip) if _under(p, path)]
        if not files:
            raise RecordError(f"{path} is not published on {BRANCH}")
        for blob, target in files:
            data = subprocess.run(["git", "cat-file", "blob", blob], cwd=work, capture_output=True, check=True).stdout
            (root / target).parent.mkdir(parents=True, exist_ok=True)
            (root / target).write_bytes(data)
    print(root / path)
    return 0


def list_records(args) -> int:
    path = record_path(args.path)
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        paths = [p for _, _, p in _entries(work, _fetch(work, _remote(args)))]
    names = sorted({p[len(path) + 1:].split("/")[0] for p in paths if p.startswith(path + "/")})
    print(json.dumps(names))
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="bir's records on the bir branch.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("publish", "fetch", "list"):
        command = sub.add_parser(name)
        command.add_argument("--repo", required=True)
        command.add_argument("--remote")
        if name == "publish":
            command.add_argument("--path", action="append", required=True)
            command.add_argument("--message")
            command.add_argument("--trailer", help="the commit trailers the harness reference defines")
        else:
            command.add_argument("--path", required=True)
        if name != "list":
            command.add_argument("--root", help="the checkout the paths are relative to (default: here)")
    args = parser.parse_args(argv)
    handlers = {"publish": publish, "fetch": fetch, "list": list_records}
    try:
        return handlers[args.command](args)
    except RecordError as error:
        print(f"record: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
