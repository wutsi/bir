"""Say which phase a story needs next: the start point of `bir-ship`.

    python3 ~/.bir/kit/scripts/ship-state.py <story-id>

Run it in the repository's clone. It reads the profile, the story's board status, its issue, its pull request with the
reviews and the deployer's comments, and the clone's branches and worktrees. It writes nothing, except the board
snapshot `gh-board.sh` keeps. The `developer` runs it for `ship <id>`, and a sprint (`sprint.py`) for each story whose lane
starts. Standard library only.

It prints why, then its result on the last line of stdout:

    why: the latest review approves the head
    step=merge story=42 pr=57 first=no status=In review

The steps, each with the agent it needs:

- `implement`: the developer. `first=yes` when nothing of the story exists yet (no pull request, branch or worktree);
- `review`: the reviewer;
- `merge`: the deployer, to merge, to resume a deployment, or to retry the cleanup of a shipped story;
- `verify`: the tester;
- `shipped`: nobody. The story is in testing, and the tester has nothing left to do;
- `done`: nobody;
- `stop`: nobody. `why` says what the user does first;
- `ask`: nobody. The states disagree, and `why` says how.

It exits 0 with a step, and 1 with `step=unknown` when a read failed.
"""

from __future__ import annotations

import importlib
import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
verify = importlib.import_module("verify")  # its profile parser: the kit has one

STATUSES = ("backlog", "triaged", "ready", "in_progress", "review", "deploying", "in_testing", "done")
# The reviewer's reviews are found by their label. A human's review, and the empty one GitHub records for a thread
# reply, have none.
REVIEW = re.compile(r"^(Round \d+|Final) — (Approved|Changes requested)")
DEPLOYER = "ai-agent: deployer;"
HANDOFF = re.compile(r"NEXT:\s*(review|implement)\b")


class ReadError(Exception):
    """GitHub, git or the profile could not be read: no step can be trusted."""


def run(*argv: str) -> str:
    try:
        result = subprocess.run(argv, capture_output=True, text=True)
    except OSError as error:
        raise ReadError(f"{argv[0]}: {error}") from error
    if result.returncode:
        raise ReadError(f"{' '.join(argv[:3])}: {result.stderr.strip() or result.returncode}")
    return result.stdout


def api(path: str, jq: str, *options: str) -> list:
    """One JSON value per line of `gh api`. `--jq` runs once per page, so a filter selects item by item."""
    rows = []
    for line in run("gh", "api", *options, path, "--jq", jq).split("\n"):  # never splitlines(): a body may hold U+2028
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError as error:
                raise ReadError(f"gh api {path}: {error}") from error
    return rows


def load_profile(root: Path) -> dict[str, str]:
    path = root / verify.PROFILE
    if not path.exists():
        raise ReadError(f"{verify.PROFILE}: missing")
    lines = verify._lines(path.read_text())
    values: dict[str, str] = {}
    try:
        for name in ("tracker", "repository", "branch", "environment"):
            rest, block = verify._block(lines, name)
            nested = verify._flow_map(rest) if rest else verify._parse_map(block)
            for key, value in (nested or {}).items():
                inline = verify._flow_map(value)  # `statuses: { ready: Ready }`
                values.update({f"{name}.{key}.{sub}": item for sub, item in inline.items()} if inline is not None
                              else {f"{name}.{key}": value})
        values = {key: verify.expand(value) if key.startswith(("tracker.", "repository.")) else value
                  for key, value in values.items()}
    except verify.VerifyError as error:
        raise ReadError(str(error)) from error
    needed = ["tracker.project", "repository.story_ref"] + [f"tracker.statuses.{key}" for key in STATUSES]
    missing = [key for key in needed if not values.get(key)]
    if missing:
        raise ReadError(f"{verify.PROFILE}: missing {', '.join(missing)}")
    return values


def has_environment(profile: dict[str, str]) -> bool:
    """The profile has `environment.test.urls` or `environment.sandbox`: the tester has somewhere to go."""
    return any(value and key.startswith(("environment.test.urls.", "environment.sandbox."))
               for key, value in profile.items())


def board_status(project: str, story: str) -> str:
    board = str(SCRIPTS / "gh-board.sh")
    run("bash", board, "snapshot", project)
    try:
        return run("bash", board, "status", story).strip()
    except ReadError:
        run("bash", board, "snapshot", project, "--refresh")
        return run("bash", board, "status", story).strip()


def pull_requests(repo: str, story_ref: str, story: str) -> list[dict]:
    """The pull requests whose body references the story. The search matches words, so `#42` also finds `#420`."""
    reference = story_ref.replace("<id>", story)
    rows = api("search/issues", ".items[] | {number, state, body, merged_at: .pull_request.merged_at}",
               "-X", "GET", "-f", f'q=repo:{repo} is:pr "{reference}" in:body')
    exact = re.compile(rf"(?<!\w){re.escape(reference)}(?!\d)")
    return [row for row in rows if exact.search(row["body"] or "")]


def latest_review(repo: str, pr: int) -> dict | None:
    rows = api(f"repos/{repo}/pulls/{pr}/reviews", ".[] | {body, commit_id, submitted_at}", "--paginate")
    rows = [row for row in rows if REVIEW.match(row["body"] or "")]
    return rows[-1] if rows else None


def latest_handoff(repo: str, pr: int) -> dict | None:
    """The deployer's last comment. It may carry no `NEXT` (a restart it reported): then it hands nothing off."""
    rows = api(f"repos/{repo}/issues/{pr}/comments", ".[] | {body, created_at}", "--paginate")
    rows = [row for row in rows if DEPLOYER in (row["body"] or "")]
    match = HANDOFF.search(rows[-1]["body"]) if rows else None
    return {"next": match.group(1), "created_at": rows[-1]["created_at"]} if match else None


def story_branch(name: str, story: str, pattern: str) -> bool:
    """The name starts as the profile's `branch.pattern` does, up to the story id. What follows the id is free, since a
    developer may shorten it. A `groom/` branch is the analyst's worktree."""
    head = pattern.split("<story-id>")[0] if "<story-id>" in pattern else "<type>/"
    start = "".join("[^/]+" if part.startswith("<") else re.escape(part) for part in re.split(r"(<[^>]+>)", head))
    return not name.startswith("groom/") and bool(re.match(rf"{start}{story}(?!\d)", name))


def local_branches() -> list[str]:
    """The clone's branches; one checked out in a worktree is among them."""
    return run("git", "for-each-ref", "--format=%(refname:short)", "refs/heads").split()


def remote_branches() -> list[str]:
    heads = run("git", "ls-remote", "--heads", "origin").splitlines()
    return [line.split("refs/heads/", 1)[1] for line in heads if "refs/heads/" in line]


def qa_state(story: str) -> dict[str, str]:
    result = subprocess.run([sys.executable, str(SCRIPTS / "qa-checklist.py"), "state", story], capture_output=True, text=True)
    words = result.stdout.split()
    if not words or words[0] == "unknown":
        raise ReadError(f"qa-checklist.py state: {result.stderr.strip() or 'unknown'}")
    return {"word": words[0], **dict(word.split("=", 1) for word in words[1:])}


def tester_step(qa: dict[str, str], bug: bool, environment: bool) -> tuple[str, str]:
    """What a story in testing needs. The number of unticked items never decides: a story whose tester was blocked is
    verified when the user runs `bir-ship` again."""
    if qa["word"] == "applied":
        return "shipped", "the tester's verdicts are applied: what is left is the user's QA"
    if qa["word"] == "ready":
        return "verify", "every criterion passed and every item is ticked: the tester moves the story to done"
    if environment:
        return "verify", "the tester has not finished this story"
    if qa.get("manual") == "0" and not bug:  # a bug's reproduction is always replayed
        return "verify", "every criterion is covered by tests: the tester needs no environment"
    return "shipped", "not verified: the profile has neither environment.test.urls nor environment.sandbox"


def review_step(review: dict | None, handoff: dict | None, head: str) -> tuple[str, str]:
    """What an open pull request of a story in review needs."""
    if review is None:
        return "review", "the pull request has no review"
    label, verdict = REVIEW.match(review["body"]).groups()
    on_head = review["commit_id"] == head
    if on_head and label == "Final" and verdict == "Changes requested":
        return "stop", "the review rounds are spent: fix the findings, then run bir-review <pr>"
    if handoff and handoff["created_at"] > review["submitted_at"]:
        if handoff["next"] == "implement" and on_head:
            return "implement", "the deployer left a conflict to the author"
        return "review", "the head moved after the deployer's handoff" if not on_head else "the deployer asks for a review"
    if not on_head:
        return "review", "the head moved after the latest review"
    if verdict == "Approved":
        return "merge", "the latest review approves the head"
    return "implement", "the latest review has findings for the author"


def decide(facts: dict) -> tuple[str, str]:
    """The first rule that matches wins. `facts` holds what `collect` read; `status` is a `tracker.statuses` key."""
    status, pr = facts["status"], facts["pr"]
    if status == "in_testing":
        if facts["left_behind"]:
            return "merge", "the story is shipped, but its local branch or worktree is left"
        return tester_step(facts["qa"], facts["bug"], facts["environment"])
    if status == "done":
        return "done", "the story is done"
    if facts["open_children"]:
        return "stop", "it is an epic with open sub-issues: ship its stories"
    if len(facts["prs"]) > 1:
        return "ask", f"several pull requests reference it: {', '.join('#' + str(p['number']) for p in facts['prs'])}"
    if pr and pr["merged_at"]:
        if status in ("review", "deploying"):
            return "merge", "the pull request is merged and its deployment is not closed"
        return "stop", "the pull request is merged, but the status is not review or deploying"
    if status in ("backlog", "triaged"):
        return "stop", "it is not groomed: run bir-groom <id>"
    if pr and pr["state"] == "closed":
        return "ask", "its pull request was closed without a merge"
    if pr:
        if status == "review":
            return review_step(facts["review"], facts["handoff"], facts["head"])
        if status == "in_progress" and facts["review"] is None:
            return "implement", "the pull request is open and not in review yet"
        return "stop", "the pull request is open, but the status is not review"
    if status in ("ready", "in_progress"):
        return "implement", "the branch has work to resume" if facts["started"] else "nothing is built yet"
    if status == "review":
        if facts["pushed"]:
            return "implement", "the branch is pushed, and has no pull request"
        return "ask", "it is in review with no pull request and no branch on origin"
    return "ask", "no pull request references it"


def collect(story: str, profile: dict[str, str]) -> dict:
    """Read what `decide` needs for this status, and no more: each read costs a call."""
    label = board_status(profile["tracker.project"], story)
    keys = [key for key in STATUSES if profile[f"tracker.statuses.{key}"] == label]
    if not keys:
        raise ReadError(f"the board status {label!r} is not one of the profile's tracker.statuses")
    facts: dict = {"status": keys[0], "label": label, "pr": None, "prs": [], "started": False, "pushed": False}
    if keys[0] == "done":
        return facts
    repo = run("gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner").strip()
    issue = api(f"repos/{repo}/issues/{story}",
                "{labels: [.labels[].name], total: (.sub_issues_summary.total // 0), "
                "completed: (.sub_issues_summary.completed // 0)}")[0]
    facts["open_children"] = issue["completed"] < issue["total"]
    facts["prs"] = pull_requests(repo, profile["repository.story_ref"], story)
    facts["pr"] = facts["prs"][-1] if facts["prs"] else None
    branches = local_branches()
    if keys[0] == "in_testing":  # the deployer's cleanup is for the merged pull request alone
        facts["pr"] = next((pr for pr in reversed(facts["prs"]) if pr["merged_at"]), None)
        facts["left_behind"] = bool(facts["pr"]) and api(
            f"repos/{repo}/pulls/{facts['pr']['number']}", "{ref: .head.ref}")[0]["ref"] in branches
        facts["bug"] = profile.get("tracker.issue_labels.bug", "bug") in issue["labels"]
        facts["environment"] = has_environment(profile)
        facts["qa"] = {} if facts["left_behind"] else qa_state(story)
        return facts
    if facts["pr"] is None:
        pattern = profile.get("branch.pattern", "")
        facts["pushed"] = any(story_branch(name, story, pattern) for name in remote_branches())
        facts["started"] = facts["pushed"] or any(story_branch(name, story, pattern) for name in branches)
    elif facts["pr"]["state"] == "open" and len(facts["prs"]) == 1:
        number = facts["pr"]["number"]
        facts["head"] = api(f"repos/{repo}/pulls/{number}", "{sha: .head.sha}")[0]["sha"]
        facts["review"] = latest_review(repo, number)
        facts["handoff"] = latest_handoff(repo, number)
    return facts


def main(argv: list[str]) -> int:
    if len(argv) != 1 or not re.fullmatch(r"#?\d+", argv[0]):
        print("usage: ship-state.py <story-id>", file=sys.stderr)
        return 2
    story = argv[0].lstrip("#")
    try:
        facts = collect(story, load_profile(Path(run("git", "rev-parse", "--show-toplevel").strip())))
        step, why = decide(facts)
    except ReadError as error:
        print(f"why: {error}")
        print(f"step=unknown story={story}")
        return 1
    pr = facts["pr"]["number"] if facts["pr"] else "-"
    first = "yes" if step == "implement" and pr == "-" and not facts["started"] else "no"
    print(f"why: {why.replace('<id>', story).replace('<pr>', str(pr))}")
    print(f"step={step} story={story} pr={pr} first={first} status={facts['label']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
