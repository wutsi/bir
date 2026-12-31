"""Tell whether a version in a file name the branch adds was taken by the default branch, and print one verdict line.

    python3 ~/.bir/kit/scripts/ordered-files.py check --base origin/<default> (--head origin/<branch> | --index)
        --paths <glob> [--paths <glob> …] --version <regex> [--any-order]

Two branches may each add a file with the same version, such as `V42__a.sql` and `V42__b.sql`. Git merges them without a
conflict, and the tool that applies the files then refuses them. Run it once per entry of the profile's
`conflicts.ordered`: `paths` and `version` are the entry's, and `--any-order` is its `increasing: false`.

- `--head` compares a commit with the base, whether or not it has merged it.
- `--index` compares what is staged, once the base is merged or being merged (`git merge --no-commit`).
- `--version` is searched in the file's name, and its first group is the version: numbers joined by `.`, `_` or `-`.
  They compare as numbers, and trailing zeros do not count: `042` is `42`, and `1.0` is `1`.
- A file whose name does not match `--version` has no version, and is skipped.
- Every file one entry's paths match shares one sequence, across folders. Run it once per entry for a separate sequence.
- Files the branch adds together may share a version (an `up` and a `down` script).

The last line of stdout is the verdict, and the exit code matches it:

- `clear` (0): no version the branch adds is taken, or below the base's latest.
- `collision` (1), after one line per file:
  - `taken <path> by <base path>`: the base has another file with that version.
  - `behind <path> latest <base path>`: the base has a higher version. Never printed with `--any-order`.
- nothing (2), the reason on stderr: git failed, or the paths hold files and `--version` reads no version in any.

It changes nothing, and does not fetch: run `git fetch origin` first. Standard library only.
"""

from __future__ import annotations

import argparse
import posixpath
import re
import subprocess
import sys


class CheckError(Exception):
    pass


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True)
    if result.returncode:
        raise CheckError(f"git {args[0]} failed: {result.stderr.strip()}")
    return result.stdout


def changed(kind: str, paths: list[str], *what: str) -> list[str]:
    """The files under the globs that `git diff` reports as added (`A`) or deleted (`D`); a rename is one of each."""
    specs = [f":(top,glob){path}" for path in paths]
    out = git("diff", "--name-only", "-z", "--no-renames", f"--diff-filter={kind}", *what, "--", *specs)
    return sorted(name for name in out.split("\0") if name)


def is_merged(base: str) -> bool:
    """The base is in HEAD, or is the commit being merged."""
    if git("rev-list", "-n", "1", f"HEAD..{base}") == "":
        return True
    merging = subprocess.run(["git", "rev-parse", "-q", "--verify", "MERGE_HEAD"], capture_output=True, text=True)
    return merging.stdout.strip() == git("rev-parse", f"{base}^{{commit}}").strip()


def version_of(path: str, pattern: re.Pattern) -> tuple[int, ...] | None:
    match = pattern.search(posixpath.basename(path))
    if not match:
        return None
    parts = re.split(r"[._-]", match.group(1) or "")
    if not all(re.fullmatch(r"[0-9]+", part) for part in parts):
        raise CheckError(f"--version reads {match.group(1)!r} in {path}: not numbers joined by '.', '_' or '-'")
    numbers = [int(part) for part in parts]
    while len(numbers) > 1 and numbers[-1] == 0:
        numbers.pop()
    return tuple(numbers)


def check(args) -> int:
    try:
        pattern = re.compile(args.version)
    except re.error as error:
        raise CheckError(f"--version is not a regular expression: {error}") from error
    if not pattern.groups:
        raise CheckError("--version has no group: put the version in parentheses")

    if args.index:
        if not is_merged(args.base):
            raise CheckError(f"--index needs {args.base} in the branch: merge {args.base} first")
        since = ["--cached", args.base]
    else:
        since = [git("merge-base", args.base, args.head).strip(), args.head]
    added, deleted = changed("A", args.paths, *since), set(changed("D", args.paths, *since))
    empty = git("hash-object", "-t", "tree", "/dev/null").strip()
    existing = [path for path in changed("A", args.paths, empty, args.base) if path not in deleted]

    versions = {path: version_of(path, pattern) for path in [*added, *existing]}
    if versions and not any(versions.values()):
        raise CheckError(f"--version reads no version in any of the {len(versions)} files --paths names")

    found = []
    for path in added:
        version = versions[path]
        if version is None:
            continue
        base = [(versions[other], other) for other in existing
                if other != path and versions[other] is not None]
        taken = [other for number, other in base if number == version]
        if taken:
            found.append(f"taken {path} by {taken[0]}")
        elif base and not args.any_order and max(base)[0] > version:
            found.append(f"behind {path} latest {max(base)[1]}")
    print("\n".join([*found, "collision" if found else "clear"]))
    return 1 if found else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check")
    c.add_argument("--base", required=True)
    side = c.add_mutually_exclusive_group(required=True)
    side.add_argument("--head")
    side.add_argument("--index", action="store_true")
    c.add_argument("--paths", action="append", required=True)
    c.add_argument("--version", required=True)
    c.add_argument("--any-order", action="store_true")
    try:
        return check(parser.parse_args(argv))
    except CheckError as error:
        print(f"ordered-files: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
