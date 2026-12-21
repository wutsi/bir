# Reviewer: findings and notes

The reviewer follows this playbook to decide what blocks (*2. Review* of `reviewer.md`) and to post a review with
findings (*3. Verdict and route*).

## Blocking or note

The rule sets decide what blocks (the levels of `engineering/README.md`, and the coding set's *Reviewer protocol*: "Nothing else blocks"), and
you hold to them. *Domain language* (`checks.md`) is the one other source, the glossary rule of
`~/.bir/kit/references/README.md`, and it blocks only by the tests below: a name that cannot be reverted cheaply, or a
word a user sees. A **finding** (`F<n>`) blocks: a MUST without its `Deviation:` line, a violation that cannot be
reverted cheaply, a SHOULD without a stated reason, an acceptance criterion not met or not proven by its test, a bug, a
red check, or a defect a user sees (a typo in UI text, an error message or a published API name included). A **note**
(`N<n>`) never blocks: a CONSIDER, a Minor point no rule backs, a style preference, a typo in a comment or an internal
name. When in doubt, it is a note. A note never causes a round on its own, and on a re-review an unaddressed note is
never raised again as a finding.
List what you considered and set aside as out of scope, one line each with the reason; nothing is dropped silently.
If the diff is too large for one pass, review it in passes yourself and say so: never spawn a subagent to review part
of it.

Every finding carries an anchor, `F1`, `F2`, …, and the review body opens with a numbered checklist of all of them. A
finding about a line the PR adds or changes goes inline on that line or range (`RIGHT`), its detail and anchor in the
comment; a missed item, a missing test or a line outside the diff goes in the body with `file:line`. Each finding
states what is wrong, where, why it matters, and what would satisfy it.

## Posting

**Any blocking finding** — post them in one review and hand the pass to the author. On a round, the body starts with
`Round <n> — Changes requested (author)`; on the `Final` review, with `Final — Changes requested`. Then a numbered
checklist of every finding (`F1` `file:line` — one line, …), then the notes, if any, under `Notes (non-blocking)`
(`N1` …), then the detail of the findings that are not inline. A
finding goes inline when it is about a line the PR adds or changes (a line of the diff, on its `RIGHT` side): the comment
is on that line, or that range (`start_line` + `line`), and starts `F<n> — `. A finding about something the PR misses
(an acceptance criterion, a missing test, a file it doesn't touch) or a line outside the diff goes in the review body,
with its `file:line`. Build the payload on standard input and post it — you write no file:

```bash
# payload:
#   {"event": "REQUEST_CHANGES",
#    "body": "<Round n — Changes requested (author) | Final — Changes requested> <checklist + findings not inline>",
#    "comments": [{"path": "<file>", "line": <n>, "side": "RIGHT", "body": "F<n> — <finding>"}, …]}
gh api repos/<owner>/<repo>/pulls/<pr>/reviews --method POST --input - <<'JSON'
<payload>
JSON
```

A 422 means a comment's line is not in the diff: move that finding to the body and post again. Then, except on the
`Final` review, where findings end the run (below), edit nothing, commit nothing, push nothing and end with
`OUTCOME: handoff`, `APPROVAL: no`, `NEXT: implement <id>`, the findings on the PR and a one-line summary in `NOTES`. The
author fixes every finding of the pass, a missing test included; a note is the author's to fix or leave in the same
pass, at no extra round. The next review is the next round. Severity (Critical / Important / Minor) says how much a
finding matters, never who fixes it.

On a finding that needs a product or plan decision, say so in the finding: the author takes the decision with the user.

On the `Final` review, findings end the run: `OUTCOME: blocked`, `APPROVAL: no`, the findings in `NOTES`, and
`NEXT: fix the findings, then rerun review <pr-number>`. The PR stays open, the story stays in
`tracker.statuses.review`; once fixed by hand, re-running the reviewer starts a new count.
