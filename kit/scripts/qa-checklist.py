"""Tick a story's covered QA checklist items once its tests are merged and green.

    python3 ~/.bir/kit/scripts/qa-checklist.py tick-covered <story-id>

Run it in the repository's clone. The analyst writes the story's `## QA` checklist, one `- [ ] AC<n> — <title>` item
per criterion, from its `## QA` heading to the `**Plan:**` line. An item whose title is followed by
` (covered by tests)` (a note may come after it) is proven by the tests the merged pull request carries, so its box is
ticked. No other item is touched or reworded: the user ticks the manual ones.

The description is read just before the edit and again after it, since the user and other agents edit it too; a
change that did not land is tried once more. The last line of stdout is `ticked AC<n> …` or `no covered QA item` (0),
or `unticked AC<n> …` (1) when the edit still failed. Standard library only.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile

COVERED = re.compile(r"^- \[ \] (AC\d+) — .+? \(covered by tests\)")


def tick_covered(body: str) -> tuple[str, list[str]]:
    lines = body.split("\n")
    ticked = []
    inside = False
    for index, line in enumerate(lines):
        if re.match(r"^##\s+QA\s*$", line):
            inside = True
            continue
        if inside and (line.startswith("**Plan:**") or re.match(r"^##?\s", line)):
            inside = False
        match = COVERED.match(line) if inside else None
        if match:
            lines[index] = "- [x]" + line[len("- [ ]"):]
            ticked.append(match.group(1))
    return "\n".join(lines), ticked


def read_body(story: str) -> str | None:
    result = subprocess.run(["gh", "api", f"repos/{{owner}}/{{repo}}/issues/{story}", "--jq", ".body"],
                            capture_output=True, text=True)
    return None if result.returncode else result.stdout.removesuffix("\n")


def write_body(story: str, body: str) -> bool:
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as handle:
        handle.write(body)
    try:
        return not subprocess.run(["gh", "issue", "edit", story, "--body-file", handle.name],
                                  capture_output=True, text=True).returncode
    finally:
        os.unlink(handle.name)


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] != "tick-covered":
        print("usage: qa-checklist.py tick-covered <story-id>", file=sys.stderr)
        return 2
    story = argv[1]
    wanted: list[str] = []
    for attempt in range(2):
        body = read_body(story)
        if body is None:
            continue
        updated, ticked = tick_covered(body)
        if not ticked:
            print(f"ticked {' '.join(wanted)}" if wanted else "no covered QA item")
            return 0
        wanted = wanted or ticked
        if write_body(story, updated) and (read_body(story) or "").rstrip("\n") == updated.rstrip("\n"):
            print(f"ticked {' '.join(wanted)}")
            return 0
    print(f"unticked {' '.join(wanted)}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
