#!/usr/bin/env python3
"""bir's release checks, run by CI: `kit/VERSION` names the release, `CHANGELOG.md` describes it.

  release.py check    kit/VERSION is X.Y.Z, the changelog's first version heading is `## vX.Y.Z`, and the version
                      is a release already tagged or newer than every tag
  release.py notes    print the changelog section of kit/VERSION, the release notes
  release.py tag      the tag kit/VERSION names, `vX.Y.Z`
  release.py bump [patch|minor|major]
                      when `## Unreleased` has entries: the next version in kit/VERSION (patch by default), and
                      that heading renamed to `## vX.Y.Z`; otherwise nothing changes (prints "nothing to release")

A release is a pull request that bumps kit/VERSION and renames `## Unreleased` to `## vX.Y.Z`. The `release` workflow
(`.github/workflows/release.yml`, run by hand) opens it with `bump`; once it is on main, CI tags it and publishes its
notes (`.github/workflows/main.yml`).
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
HEADING = re.compile(r"^## (\S+)\s*$", re.M)


def version(root: Path = ROOT) -> str:
    return (root / "kit/VERSION").read_text().strip()


def _key(text: str) -> tuple:
    match = SEMVER.match(text.removeprefix("v"))
    return tuple(int(part) for part in match.groups()) if match else ()


def tags(root: Path = ROOT) -> list[str]:
    out = subprocess.run(["git", "tag", "--list", "v*"], cwd=root, capture_output=True, text=True).stdout
    return [tag for tag in out.split() if _key(tag)]


def notes(root: Path = ROOT) -> str:
    """The text under `## v<VERSION>`, up to the next heading of its level."""
    text = (root / "CHANGELOG.md").read_text()
    headings = list(HEADING.finditer(text))
    for index, heading in enumerate(headings):
        if heading.group(1) == f"v{version(root)}":
            end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
            return text[heading.end():end].strip() + "\n"
    raise SystemExit(f"CHANGELOG.md has no `## v{version(root)}` section")


PARTS = ("patch", "minor", "major")


def next_version(root: Path = ROOT, released: list[str] | None = None, part: str = "patch") -> str:
    """The version after the newest of kit/VERSION and the release tags, one `part` up."""
    released = tags(root) if released is None else released
    newest = max([f"v{version(root)}", *released], key=_key)
    major, minor, patch = _key(newest)
    return {"major": f"{major + 1}.0.0", "minor": f"{major}.{minor + 1}.0", "patch": f"{major}.{minor}.{patch + 1}"}[part]


def bump(root: Path = ROOT, released: list[str] | None = None, part: str = "patch") -> str | None:
    """Release the Unreleased entries as the next version. Returns the new version, or None with nothing to release."""
    path = root / "CHANGELOG.md"
    text = path.read_text()
    headings = list(HEADING.finditer(text))
    for index, heading in enumerate(headings):
        if heading.group(1) != "Unreleased":
            continue
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        if not text[heading.end():end].strip():
            return None
        new = next_version(root, released, part)
        path.write_text(text[:heading.start()] + f"## v{new}" + heading.group(0)[len("## Unreleased"):] + text[heading.end():])
        (root / "kit/VERSION").write_text(new + "\n")
        return new
    return None


def check(root: Path = ROOT, released: list[str] | None = None) -> list[str]:
    """The problems, in check order; an empty list passes."""
    current = version(root)
    if not SEMVER.match(current):
        return [f"kit/VERSION is `{current}`, not X.Y.Z"]
    problems = []
    first = next((h.group(1) for h in HEADING.finditer((root / "CHANGELOG.md").read_text()) if _key(h.group(1))), None)
    if first != f"v{current}":
        problems.append(f"the changelog's first version heading is `## {first}`, kit/VERSION says v{current}: bump "
                        f"both together, renaming `## Unreleased` to `## v<VERSION>`")
    released = tags(root) if released is None else released
    newest = max(released, key=_key, default=None)
    if f"v{current}" not in released and newest and _key(current) <= _key(newest):
        problems.append(f"v{current} is not newer than the newest release, {newest}")
    return problems


def main(argv: list[str]) -> int:
    command = argv[0] if argv else "check"
    if command == "tag":
        print(f"v{version()}")
    elif command == "notes":
        sys.stdout.write(notes())
    elif command == "bump":
        part = argv[1] if len(argv) > 1 else "patch"
        if part not in PARTS:
            print(f"bump takes one of {', '.join(PARTS)}")
            return 2
        new = bump(part=part)
        print(f"v{new}" if new else "nothing to release")
    elif command == "check":
        problems = check()
        for problem in problems:
            print(f"✗ {problem}")
        if not problems:
            print(f"✓ v{version()}")
        return 1 if problems else 0
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
