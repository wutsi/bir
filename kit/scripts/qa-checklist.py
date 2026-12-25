"""Tick a story's QA checklist items: the covered ones at the close, then the ones the tester verified.

    python3 ~/.bir/kit/scripts/qa-checklist.py tick-covered <story-id>
    python3 ~/.bir/kit/scripts/qa-checklist.py state <story-id>
    python3 ~/.bir/kit/scripts/qa-checklist.py apply <story-id>

Run it in the repository's clone. The analyst writes the story's `## QA` checklist, one `- [ ] AC<n> — <title>` item
per criterion, from its `## QA` heading to the `**Plan:**` line. No command touches a line outside it. The description
is read just before an edit and again after it, since the user and other agents edit it too; a change that did not
land is tried once more. The last line of stdout is the result. Standard library only.

`tick-covered` is the deployer's. An item whose title is followed by ` (covered by tests)` (a note may come after it)
is proven by the tests the merged pull request carries, so its box is ticked. It prints `ticked AC<n> …` or
`no covered QA item` (0), or `unticked AC<n> …` (1) when the edit still failed.

`state` and `apply` read the tester's comment on the story: the newest one by the repository's owner, a member or a
collaborator, with the tester's footer and this marker (`-` is an empty list):

    <!-- bir-tester story=42 env=test verdict=FAIL pass=AC1,AC2 fail=AC3 applied=no -->

`apply` ticks each unticked item that passed, and labels it ` — verified on <env>` unless it is a covered one. It
unticks a covered item that failed, and leaves any other failed item alone. Then it sets `applied=yes` in the comment,
so a later run never applies old verdicts again. It prints `applied ticked=<list> unticked=<list>` or
`no pending comment` (0), or `not-applied read|checklist|mark` (1).

`state` prints what is left for the tester, then the number of unticked `AC<n>` items:

- `none unticked=<n>`: the tester has no comment on the story;
- `pending unticked=<n>`: its verdicts are not applied yet;
- `applied unticked=<n>`: they are;
- `ready unticked=0`: they are, the story's verdict is `PASS`, and no box of the checklist is unticked;
- `unknown` (1): GitHub could not be read.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

COVERED = re.compile(r"^- \[ \] (AC\d+) — .+? \(covered by tests\)")
ITEM = re.compile(r"^- \[([ xX])\] (AC\d+) — ")
OPEN_BOX = re.compile(r"^\s*[-*+] \[ \] ")
COVERED_SUFFIX = " (covered by tests)"
LABEL = re.compile(r" — verified on (?:test|sandbox)\s*$")
MARKER = re.compile(r"<!-- bir-tester story=(?P<story>\d+) env=(?P<env>test|sandbox) "
                    r"verdict=(?P<verdict>PASS|FAIL|NOT-VERIFIED) pass=(?P<passed>-|AC\d+(?:,AC\d+)*) "
                    r"fail=(?P<failed>-|AC\d+(?:,AC\d+)*) applied=(?P<applied>yes|no) -->")
TESTER = "ai-agent: tester;"
# Anyone may comment on a public issue: only these may tick a box through the marker.
TRUSTED = {"OWNER", "MEMBER", "COLLABORATOR"}


class GhError(Exception):
    """A read of GitHub failed, or its reply is not what was asked for."""


def _checklist(lines: list[str]):
    """The index and text of each line of the `## QA` checklist."""
    inside = False
    for index, line in enumerate(lines):
        if re.match(r"^##\s+QA\s*$", line):
            inside = True
            continue
        if inside and (line.startswith("**Plan:**") or re.match(r"^##?\s", line)):
            inside = False
        if inside:
            yield index, line


def tick_covered(body: str) -> tuple[str, list[str]]:
    lines = body.split("\n")
    ticked = []
    for index, line in _checklist(lines):
        match = COVERED.match(line)
        if match:
            lines[index] = "- [x]" + line[len("- [ ]"):]
            ticked.append(match.group(1))
    return "\n".join(lines), ticked


def apply_verdicts(body: str, env: str, passed: set[str], failed: set[str]) -> tuple[str, list[str], list[str]]:
    lines = body.split("\n")
    ticked, unticked = [], []
    for index, line in _checklist(lines):
        match = ITEM.match(line)
        if not match:
            continue
        done, name = match.group(1) != " ", match.group(2)
        text = line[len("- [ ]"):]
        covered = COVERED_SUFFIX in line
        if name in passed and not done:
            lines[index] = "- [x]" + (text if covered else f"{LABEL.sub('', text).rstrip()} — verified on {env}")
            ticked.append(name)
        elif name in failed and done and covered:
            lines[index] = "- [ ]" + text
            unticked.append(name)
    return "\n".join(lines), ticked, unticked


def count_unticked(body: str) -> int:
    items = (ITEM.match(line) for _, line in _checklist(body.split("\n")))
    return sum(1 for item in items if item and item.group(1) == " ")


def has_open_box(body: str) -> bool:
    return any(OPEN_BOX.match(line) for _, line in _checklist(body.split("\n")))


def read_body(story: str) -> str | None:
    result = subprocess.run(["gh", "api", f"repos/{{owner}}/{{repo}}/issues/{story}", "--jq", ".body"],
                            capture_output=True, text=True)
    return None if result.returncode else result.stdout.removesuffix("\n")


def tester_comment(story: str) -> dict | None:
    result = subprocess.run(["gh", "api", f"repos/{{owner}}/{{repo}}/issues/{story}/comments", "--paginate", "--jq",
                             ".[] | {id, body, author_association}"], capture_output=True, text=True)
    if result.returncode:
        raise GhError(result.stderr.strip())
    found = None
    for line in result.stdout.split("\n"):  # never splitlines(): a comment may hold a U+0085 or a U+2028
        if not line.strip():
            continue
        try:
            comment = json.loads(line)
        except ValueError as error:
            raise GhError(f"unreadable comments: {error}") from error
        body = comment["body"] or ""
        if comment["author_association"] not in TRUSTED or TESTER not in body:
            continue
        markers = [m for m in MARKER.finditer(body) if m["story"] == story]
        if markers:
            fields = markers[-1].groupdict()
            names = {key: set() if fields[key] == "-" else set(fields[key].split(",")) for key in ("passed", "failed")}
            found = {"id": comment["id"], "body": body, "env": fields["env"], "verdict": fields["verdict"],
                     "applied": fields["applied"] == "yes", **names}
    return found


def _with_body_file(body: str, command) -> bool:
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as handle:
        handle.write(body)
    try:
        return not subprocess.run(command(handle.name), capture_output=True, text=True).returncode
    finally:
        os.unlink(handle.name)


def write_body(story: str, body: str) -> bool:
    return _with_body_file(body, lambda path: ["gh", "issue", "edit", story, "--body-file", path])


def mark_applied(comment: dict) -> bool:
    body = MARKER.sub(lambda m: m.group(0).replace("applied=no", "applied=yes"), comment["body"])
    return _with_body_file(body, lambda path: ["gh", "api", "-X", "PATCH",
                                               f"repos/{{owner}}/{{repo}}/issues/comments/{comment['id']}",
                                               "-F", f"body=@{path}"])


def run_tick_covered(story: str) -> int:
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


def run_apply(story: str) -> int:
    try:
        comment = tester_comment(story)
    except GhError as error:
        print(error, file=sys.stderr)
        print("not-applied read")
        return 1
    if comment is None or comment["applied"]:
        print("no pending comment")
        return 0
    first: tuple[list[str], list[str]] | None = None
    for attempt in range(2):
        body = read_body(story)
        if body is None:
            continue
        updated, ticked, unticked = apply_verdicts(body, comment["env"], comment["passed"], comment["failed"])
        first = first or (ticked, unticked)
        if updated == body or (write_body(story, updated)
                               and (read_body(story) or "").rstrip("\n") == updated.rstrip("\n")):
            break
    else:
        print("not-applied checklist")
        return 1
    if not mark_applied(comment):
        print("not-applied mark")
        return 1
    print("applied ticked={} unticked={}".format(*(",".join(names) or "-" for names in first)))
    return 0


def run_state(story: str) -> int:
    try:
        comment = tester_comment(story)
    except GhError as error:
        print(error, file=sys.stderr)
        comment, body = None, None
    else:
        body = read_body(story)
    if body is None:
        print("unknown")
        return 1
    if comment is None:
        word = "none"
    elif not comment["applied"]:
        word = "pending"
    elif comment["verdict"] == "PASS" and not has_open_box(body):
        word = "ready"
    else:
        word = "applied"
    print(f"{word} unticked={count_unticked(body)}")
    return 0


COMMANDS = {"tick-covered": run_tick_covered, "state": run_state, "apply": run_apply}


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] not in COMMANDS:
        print(f"usage: qa-checklist.py {'|'.join(COMMANDS)} <story-id>", file=sys.stderr)
        return 2
    return COMMANDS[argv[0]](argv[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
