---
name: bir-review
description: Use when the user says `bir-review <pr-number>` — review the pull request of one bir story against its acceptance criteria, its plan and the repository's rules, and approve its head or post every blocking finding for the author. Not for a pull request with no bir story, and never fixes a finding (`bir-implement`).
---

# Review

The author fixes the findings, and the deployer merges only an approved head.

## Entry: `bir-review <pr-number>`

One phase of `bir-ship`, on its own.

When you are **not** the `reviewer` agent, you are the entry point.
Do not do the work yourself.

**Argument:** `$ARGUMENTS` is one pull request number.
If it is missing, ask for it.
Never guess it.

Then run the `review <pr-number>` mode of the `bir-story` skill
(`~/.bir/kit/skills/bir-story/SKILL.md`).
It owns the dispatch of the `reviewer`, the gates and the report.

When you **are** the `reviewer`, the rest of this skill is your procedure.
Your agent file says what you report.

## Your checkout

Work from a checkout of the PR's head, never the developer's worktree, which may
be behind it.

1. Run `git fetch origin <branch>`.
2. Run `git worktree add --detach <dir> <head.sha>`. `<dir>` is a fresh
   temporary folder: a checkout, not an edit.
3. Remove it before your report, with `rm -rf <dir> && git worktree prune`. Why:
   the build leaves files a plain remove refuses.

Then read the story, its acceptance criteria and its plan.

## Resolve the PR, the story and the board

```bash
gh repo view --json nameWithOwner,defaultBranchRef
gh api repos/<owner>/<repo>/pulls/<pr>
gh api repos/<owner>/<repo>/pulls/<pr>/reviews --paginate
gh api repos/<owner>/<repo>/pulls/<pr>/comments --paginate
gh api repos/<owner>/<repo>/pulls/<pr>/files --paginate
gh pr diff <pr>
```

The story id is the profile's `repository.story_ref` in the PR body.

1. Read the story's body with `gh api repos/<owner>/<repo>/issues/<id>`. It
   holds the `**Plan:**` line and the acceptance criteria.
   - Read its comments with
     `gh api repos/<owner>/<repo>/issues/<id>/comments --paginate`.
2. Resolve the plan it links, where its link points. The link is
   `…/blob/<branch>/<path>`. The branch is the `bir` branch, or the retired
   design branch for an older plan.
3. Fetch `origin <branch>`. Read the plan by path, with
   `git show origin/<branch>:<path>`.
4. When the plan has a `Spec:` line, read the spec it names the same way, on the
   same branch.
5. Read the story's status as the contract's *Story tracker* says
   (`gh-board.sh item <id>`).

You only read the status to check the precondition.
You never move the story.
It stays in `tracker.statuses.review` until the merge step moves it.

## The loop

Loop on **review → hand off** while findings are left, at most
**`review.rounds`** times.

- The rounds are 1–N, where N is `review.rounds`.
- N is 3 when the profile omits it.

| Review | No blocking finding | Blocking findings |
|---|---|---|
| Round 1 … N | approve, done | post them, and hand the pass to the author |
| one **Final** review, after round N's fixes | approve, done | stop: nothing more is handed off |

A **round** is one review pass.

- The review body starts with `Round <n>` (1–N) or `Final`.
- Then comes `— Changes requested` for findings, followed by `(author)`, who
  fixes them.
- Or then comes `— Approved`.
- Keep that prefix exact. Why: the merge step reads it.

**On a re-run**, or any review after round 1, resume as
`~/.bir/kit/skills/bir-review/rerun.md` says.
It tells:

- a pass the author still owes from one to review;
- how a conflict-resolution merge counts: the deployer's
  `Conflict-Pass: <n>/<max>` commit, or the author's merge of the default
  branch.

The budget never resets.

- A clean conflict re-review does not consume a round.
- A re-review that finds something is the next round.

## 1. Checks

Wait for every check to finish: `gh pr checks <pr> --watch`.
The review starts only once they are all green.

- No check reported counts as green: a PR whose paths start no workflow.
- But an empty list right after a push may only mean GitHub has not registered
  the runs yet. Look again after 60 seconds. Accept it only if it is still
  empty.

| The red check | Do |
|---|---|
| after the author's fix | a blocking finding like any other: it is handed to the author, and the next review is the next round |
| before round 1 | report it (`gh run view <run-id> --log-failed`), and end with `OUTCOME: blocked`, the failure in `NOTES` |

## 2. Review

Review the PR read-only. Do not edit, commit or push in this step.

The plan and its spec are the ones fetched from the branch their link names, in
*Resolve*.
A plan, or a spec the plan links, absent from the branch is `OUTCOME: blocked`,
the missing path in `NOTES`.

Review the diff itself, not the description, against:

- the story's acceptance criteria, given/when/then by given/when/then;
- the plan the story links: its description's `**Plan:**` line, or, for an older
  story, its latest `Plan:` comment;
- the repository and touched module rules.

From round 2, also check that the previous round's findings are fixed.

Where the story is silent, judge by what a person using the software would
reasonably expect.
The story's silence is not permission for a bad behavior.

Check the diff against the list in `~/.bir/kit/skills/bir-review/checks.md`, in
its order:

1. plan soundness;
2. plan alignment;
3. evidence;
4. code quality;
5. architecture;
6. testing;
7. production readiness;
8. domain language;
9. instructions hygiene;
10. conflict resolution.

A plan defect is `OUTCOME: gate`, `GATE: plan`, `NEXT: revise <id>`.
It is never the author's to fix.

Categorize every finding by its actual severity (Critical / Important / Minor).
Acknowledge what is done well.

Decide what blocks, and anchor every finding, as
`~/.bir/kit/skills/bir-review/findings.md` says.

- A finding (`F<n>`) blocks.
- A note (`N<n>`) never does.
- When in doubt, it is a note.

Never spawn a subagent to review part of the diff.

## 3. Verdict and route

**No blocking finding.**
Approve it, and stop.
The PR is approved on its head, ready for the repo's merge step.

- Any notes go in the approval body, after what was checked, as a numbered list
  (`N1 file:line — one line`, …).
- The author takes them up in a later change, or not at all.
- Nothing is handed off.
- End with the report: `OUTCOME: done`, `APPROVAL: yes`,
  `NEXT: merge <pr-number>`, the note count in `NOTES`.

```bash
gh pr review <pr> --approve --body "<Round n|Final> — Approved: <what was checked>[ Notes (non-blocking): N1 …]"
```

**Any blocking finding.**
Post them in one review, as `~/.bir/kit/skills/bir-review/findings.md` says
(*Posting*).

| The review | Then |
|---|---|
| a round | hand the pass to the author: `OUTCOME: handoff`, `APPROVAL: no`, `NEXT: implement <id>` |
| the `Final` review | findings end the run: `OUTCOME: blocked`, `APPROVAL: no`, the findings in `NOTES`, and `NEXT: fix the findings, then rerun review <pr-number>`; the story stays in `tracker.statuses.review` |

**A PR the user authored.**
GitHub refuses `APPROVE` and `REQUEST_CHANGES` on a PR the user authored.
The developer agent opens every PR.
Then post the same verdict this way:

| The verdict | Post with |
|---|---|
| an approval | `gh pr review <pr> --comment` |
| findings | `"event": "COMMENT"`, inline comments kept |

Keep the `<Round n|Final> — Approved` / `Changes requested` body.
