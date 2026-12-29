# Reviewer: findings and notes

The reviewer follows this playbook for two things:

- to decide what blocks (*2. Review* of `SKILL.md`);
- to post a review with findings (*3. Verdict and route*).

## Blocking or note

The rule sets decide what blocks, and you hold to them.
They are the levels of `engineering/README.md`, and the coding set's *Reviewer
protocol* ("Nothing else blocks").

The protocol's tiers map onto this playbook's two kinds:

- its *Blocking* tier becomes an `F<n>`;
- its *Finding* tier becomes an `F<n>` too;
- its *Suggestion* tier becomes an `N<n>`.

*Domain language* (`checks.md`) is another source: the glossary rule of
`~/.bir/kit/references/README.md`.
It blocks only by the tests below: a name that cannot be reverted cheaply, or a
word a user sees.

*The decisions* and *Evidence* (`checks.md`) block too.
Their rules are the agent principles (`~/.bir/kit/references/principles/`).

The table's last seven blocking rows are the kit's own blockers, beyond the rule
sets.

| A **finding** (`F<n>`) blocks | A **note** (`N<n>`) never blocks |
|---|---|
| a MUST without its `Deviation:` line | a CONSIDER |
| a violation that cannot be reverted cheaply | a Minor point no rule backs |
| a SHOULD without a stated reason | a style preference |
| an acceptance criterion not met, or not proven by its test | a typo in a comment or an internal name |
| a bug | |
| a red check | |
| a decision that *The decisions* rejects, or one not recorded | a decision you would have made differently |
| a claim or a dependency that *Evidence* rejects | |
| a finding of *The project's architecture* (`checks.md`) | merged code that already disagreed with `ARCHITECTURE.md` |
| a defect a user sees (a typo in UI text, an error message or a published API name included) | |

- When in doubt, it is a note.
- A note never causes a round on its own.
- On a re-review, an unaddressed note is never raised again as a finding.

List what you considered and set aside as out of scope, one line each, with the
reason.
Nothing is dropped silently.

If the diff is too large for one pass, review it in passes yourself, and say so.
Never spawn a subagent to review part of it.
The explore helper may only locate code for you.

**Anchors.**
Every finding carries an anchor: `F1`, `F2`, ….
The review body opens with a numbered checklist of all of them.

| The finding is about | It goes |
|---|---|
| a line the PR adds or changes | inline, on that line or range (`RIGHT`), its detail and anchor in the comment |
| a missed item, a missing test, or a line outside the diff | in the body, with `file:line` |

Each finding states:

- what is wrong;
- where;
- why it matters;
- what would satisfy it.

## Posting

**Any blocking finding.**
Post them in one review, and hand the pass to the author.

The body starts with:

| The review | The body starts |
|---|---|
| a round | `Round <n> — Changes requested (author)` |
| the `Final` review | `Final — Changes requested` |

Then the body holds, in order:

1. a numbered checklist of every finding (`F1 file:line — one line`, …);
2. the notes, if any, under `Notes (non-blocking)` (`N1` …);
3. the detail of the findings that are not inline.

**Inline.**
A finding goes inline when it is about a line the PR adds or changes: a line of
the diff, on its `RIGHT` side.

- The comment is on that line, or that range (`start_line` + `line`).
- It starts `F<n> — `.

**In the body.**
A finding goes in the review body, with its `file:line`, when it is about either
of these:

- something the PR misses: an acceptance criterion, a missing test, a file it
  doesn't touch;
- a line outside the diff.

Build the payload on standard input, and post it. You write no file:

```bash
# payload:
#   {"event": "REQUEST_CHANGES",
#    "body": "<Round n — Changes requested (author) | Final — Changes requested> <checklist + findings not inline>",
#    "comments": [{"path": "<file>", "line": <n>, "side": "RIGHT", "body": "F<n> — <finding>"}, …]}
gh api repos/<owner>/<repo>/pulls/<pr>/reviews --method POST --input - <<'JSON'
<payload>
JSON
```

A 422 means a comment's line is not in the diff.
Move that finding to the body, and post again.

**Then, on a round.** The `Final` review differs (below).

- Edit nothing, commit nothing, push nothing.
- End with `OUTCOME: handoff`, `APPROVAL: no`, `NEXT: implement <id>`, the
  findings on the PR, and a one-line summary in `NOTES`.

The author fixes every finding of the pass, a missing test included.

- A note is the author's to fix or leave in the same pass, at no extra round.
- The next review is the next round.
- Severity (Critical / Important / Minor) says how much a finding matters, never
  who fixes it.

On a finding that needs a product decision, say so in the finding.
The author settles it as `~/.bir/kit/references/principles/decision.md` says.
A plan defect is never a finding: report it as *Plan soundness* (`checks.md`)
says.

**On the `Final` review**, findings end the run.

- End with `OUTCOME: blocked`, `APPROVAL: no`, the findings in `NOTES`, and
  `NEXT: fix the findings, then rerun review <pr-number>`.
- The PR stays open. The story stays in `tracker.statuses.review`.
- Once fixed by hand, re-running the reviewer starts a new count.
