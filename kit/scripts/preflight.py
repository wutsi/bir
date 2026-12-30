"""Check the environment a story will be verified in before any code is written.

    python3 ~/.bir/kit/scripts/preflight.py <story-id>

Run it in the repository's clone. It reads the story, its plan on the `bir` branch and the project profile. Its last
line says what to do:

- `skip: every criterion is covered by tests, and the story is not a bug`: the story needs no environment;
- `ready: <env>`: the environment has every variable it requires;
- `<env>: not ready, <n> variables missing (...): <blocked>`: ask the user whether to stop or continue.

It checks the variables of the environment the `tester` would use: `sandbox` when the plan's `## QA` names it, else
`test` when `environment.test.urls` is set, else `sandbox`. It never prints a value. Standard library only.
"""

from __future__ import annotations

import base64
import importlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
check_kit = importlib.import_module("check_kit")

ITEM = re.compile(r"^- \[[ xX]\] (AC\d+) — ")
COVERED = " (covered by tests)"
SANDBOX = re.compile(r"^\*\*Environment:\*\*\s+sandbox\s*$", re.MULTILINE)


class ReadError(Exception):
    """The story, its plan or the profile could not be read."""


def gh(*args: str) -> str:
    try:
        result = subprocess.run(["gh", *args], capture_output=True, text=True)
    except OSError as error:
        raise ReadError(f"gh: {error}") from error
    if result.returncode:
        raise ReadError(result.stderr.strip() or f"gh {' '.join(args[:2])} failed")
    return result.stdout


def checklist(body: str) -> list[str]:
    """The story's `## QA` checklist AC<n> lines."""
    items = []
    inside = False
    for line in body.split("\n"):
        if re.match(r"^##\s+QA\s*$", line):
            inside = True
            continue
        if inside and (line.startswith("**Plan:**") or re.match(r"^##?\s", line)):
            inside = False
        if inside and ITEM.match(line):
            items.append(line)
    return items


def has_urls(block: list[tuple[int, str]]) -> bool:
    """Whether an environment block sets non-empty `urls`."""
    for index, (_, line) in enumerate(block):
        clean = check_kit._profile_comment_free(line)
        stripped = clean.strip()
        if not stripped.startswith("urls:"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        rest = stripped.partition(":")[2].strip()
        if rest.startswith("{"):
            return bool(rest.strip("{} ").strip())
        if rest:
            return True
        for _, child_line in block[index + 1:]:
            child_clean = check_kit._profile_comment_free(child_line)
            if not child_clean.strip():
                continue
            child_indent = len(child_line) - len(child_line.lstrip(" "))
            if child_indent <= indent:
                break
            if ":" in child_clean:
                return True
        return False
    return False


def plan_environment(story: str) -> str | None:
    """The `**Environment:**` value of the story's plan, when it names one."""
    try:
        content = gh("api", f"repos/{{owner}}/{{repo}}/contents/.bir/stories/{story}/plan.md?ref=bir", "--jq", ".content")
        text = base64.b64decode(content).decode("utf-8")
    except (ReadError, ValueError, UnicodeDecodeError):
        return None
    return "sandbox" if SANDBOX.search(text) else None


def choose_environment(story: str, project: Path) -> str:
    if plan_environment(story) == "sandbox":
        return "sandbox"
    blocks = check_kit._environment_blocks(check_kit._read(project / check_kit.PROFILE))
    return "test" if "test" in blocks and has_urls(blocks["test"]) else "sandbox"


def main(argv: list[str]) -> int:
    if len(argv) != 1 or not re.fullmatch(r"#?\d+", argv[0]):
        print("usage: preflight.py <story-id>", file=sys.stderr)
        return 2
    story = argv[0].lstrip("#")
    try:
        project = Path(subprocess.run(
            ["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True
        ).stdout.strip())
        issue = json.loads(gh("api", f"repos/{{owner}}/{{repo}}/issues/{story}"))
        scalars = check_kit._profile_scalars(project)
        bug = scalars.get("tracker.issue_labels.bug", "bug")
        labels = {label.get("name") for label in issue.get("labels", [])}
        items = checklist(issue.get("body") or "")
        if items and all(COVERED in item for item in items) and bug not in labels:
            print("skip: every criterion is covered by tests, and the story is not a bug")
            return 0
        env = choose_environment(story, project)
        names = check_kit.environment_names(project, env)
        missing = [name for name in names if not os.environ.get(name)]
        if missing:
            print(check_kit.readiness_line(env, missing))
        else:
            print(f"ready: {env}")
        return 0
    except (ReadError, OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"preflight: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
