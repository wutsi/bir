"""Log where a project document and the code disagree, until `bir-align` settles it.

    python3 ~/.bir/kit/scripts/contradictions.py add --file <document> (--line <n> | --missing '<name>')
        --what '<one sentence>' --by <agent> [--code <path:line>] [--story <id>] [--after-merge] [--kept]
    python3 ~/.bir/kit/scripts/contradictions.py list [--file <document> …] [--status open|pending|kept|all]
    python3 ~/.bir/kit/scripts/contradictions.py merged <story-id>
    python3 ~/.bir/kit/scripts/contradictions.py keep <entry-id> …
    python3 ~/.bir/kit/scripts/contradictions.py close <entry-id> …

The log is `.bir/contradictions.jsonl` in the repository's main checkout, whichever worktree this runs in: an agent's
worktree is deleted at the end of its run. It is local, and never committed or published. Losing it loses nothing for
good, since `bir-align` compares each whole document with the code.

- `add` prints one line: `logged <id>`, `known <id>` (already there), `kept <id>` (the user chose to keep the document
  as it is), or `skipped: <why>` when the repository has no such document.
  - `--line` is the line of the document that is wrong. Its text is what identifies the entry, so an entry survives a
    line number that moves, and two agents that find the same line log it once.
  - `--missing` names what the document lacks: a term, a component.
  - `--after-merge` says that it is true only once the story merges. It needs `--story`. The entry is `pending`.
  - `--kept` logs a line the user refused to change, so it is not suggested again.
- `list` prints one JSON object per line, the `open` entries by default.
- `merged` turns the pending entries of a merged story `open`.
- `keep` marks entries as refused by the user. `close` removes entries that are settled.

Exit codes: 0, or 2 with the reason on stderr. Standard library only.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

DOCUMENTS = ("PRODUCT.md", "GLOSSARY.md", "DESIGN.md", "ARCHITECTURE.md")
LOG = ".bir/contradictions.jsonl"


class LogError(Exception):
    pass


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True)
    if result.returncode:
        raise LogError(f"git {args[0]} failed: {result.stderr.strip()}")
    return result.stdout


def main_checkout() -> Path:
    """The first entry of `git worktree list` is always the main worktree."""
    return Path(git("worktree", "list", "--porcelain").splitlines()[0][len("worktree "):])


@contextlib.contextmanager
def locked(log: Path):
    """One writer at a time: a sprint's lanes log in parallel."""
    log.parent.mkdir(exist_ok=True)
    with open(log.with_suffix(".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def read(log: Path) -> list[dict]:
    if not log.exists():
        return []
    entries = []
    for number, line in enumerate(log.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise LogError(f"{log}:{number} is not JSON ({error}): fix or delete that line") from error
    return entries


def write(log: Path, entries: list[dict]) -> None:
    draft = log.with_suffix(".tmp")
    draft.write_text("".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries), encoding="utf-8")
    os.replace(draft, log)


def entry_id(document: str, kind: str, text: str) -> str:
    words = " ".join(re.findall(r"\w+", text.casefold()))
    return hashlib.sha256(f"{document}\n{kind}\n{words}".encode()).hexdigest()[:8]


def statement(document: Path, number: int) -> str:
    lines = document.read_text(encoding="utf-8").splitlines()
    text = lines[number - 1].strip() if 0 < number <= len(lines) else ""
    if not re.search(r"\w", text):
        raise LogError(f"{document.name}:{number} holds no text")
    return text


def add(log: Path, args: argparse.Namespace) -> str:
    if args.after_merge and args.story is None:
        raise LogError("--after-merge needs --story")
    document = Path(git("rev-parse", "--show-toplevel").strip()) / args.file
    if not document.is_file():
        return f"skipped: the repository has no {args.file}"
    kind = "missing" if args.missing else "says"
    text = args.missing or statement(document, args.line)
    if not re.search(r"\w", text):
        raise LogError("--missing is empty")
    key = entry_id(args.file, kind, text)
    with locked(log):
        entries = read(log)
        entry = next((e for e in entries if e["id"] == key), None)
        verdict = "logged" if entry is None else "kept" if entry["status"] == "kept" else "known"
        if entry is None:
            entry = {"id": key, "status": "pending" if args.after_merge else "open", "file": args.file, kind: text,
                     "code": args.code, "what": args.what, "stories": [], "by": args.by}
            entries.append(entry)
        entry["code"] = entry["code"] or args.code
        # Once one agent sees it in the merged code, it no longer waits for a story.
        if entry["status"] == "pending" and not args.after_merge:
            entry["status"] = "open"
        if args.story is not None and args.story not in entry["stories"]:
            entry["stories"].append(args.story)
        if args.kept:
            entry["status"] = verdict = "kept"
        write(log, entries)
    return f"{verdict} {key}"


def select(entries: list[dict], args: argparse.Namespace) -> list[dict]:
    return [
        entry for entry in entries
        if (not args.file or entry["file"] in args.file)
        and args.status in ("all", entry["status"])
    ]


def settle(log: Path, command: str, ids: list[str]) -> None:
    with locked(log):
        entries = read(log)
        unknown = sorted(set(ids) - {entry["id"] for entry in entries})
        # An entry already closed is settled: closing it again is not an error.
        if unknown and command == "keep":
            raise LogError(f"no such entry: {', '.join(unknown)}")
        if command == "close":
            entries = [entry for entry in entries if entry["id"] not in ids]
        for entry in entries:
            if command == "keep" and entry["id"] in ids:
                entry["status"] = "kept"
        write(log, entries)


def merged(log: Path, number: int) -> None:
    if not log.exists():
        return
    with locked(log):
        entries = read(log)
        for entry in entries:
            if entry["status"] == "pending" and number in entry["stories"]:
                entry["status"] = "open"
        write(log, entries)


def story(value: str) -> int:
    return int(value.lstrip("#"))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Log where a project document and the code disagree.")
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("add")
    new.add_argument("--file", required=True, choices=DOCUMENTS)
    where = new.add_mutually_exclusive_group(required=True)
    where.add_argument("--line", type=int)
    where.add_argument("--missing")
    new.add_argument("--what", required=True)
    new.add_argument("--by", required=True)
    new.add_argument("--code")
    new.add_argument("--story", type=story)
    new.add_argument("--after-merge", action="store_true")
    new.add_argument("--kept", action="store_true")
    show = sub.add_parser("list")
    show.add_argument("--file", nargs="+", choices=DOCUMENTS)
    show.add_argument("--status", choices=("open", "pending", "kept", "all"), default="open")
    sub.add_parser("merged").add_argument("story", type=story)
    for name in ("keep", "close"):
        sub.add_parser(name).add_argument("ids", nargs="+")
    args = parser.parse_args(argv)
    try:
        log = main_checkout() / LOG
        if args.command == "add":
            print(add(log, args))
        elif args.command == "list":
            for entry in select(read(log), args):
                print(json.dumps(entry, ensure_ascii=False))
        elif args.command == "merged":
            merged(log, args.story)
        else:
            settle(log, args.command, args.ids)
    except (LogError, OSError) as error:
        print(f"contradictions: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
