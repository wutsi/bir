# Analyst: revise a plan

The analyst runs this playbook for `revise <story-id>`, after *Start in a fresh
grooming worktree* and *Resolve the story and its board* in `SKILL.md`.
Section names below are `SKILL.md`'s unless a file is named.

`revise <story-id>` changes the plan of a groomed story where it stands.
It fixes one of these:

- a defect an agent could not edit: the reviewer's *Plan soundness*, or the
  developer's plan that contradicts a rule or the prototype;
- a `manual` QA script the user could not follow as written.

The dispatch prompt carries the defect: the gating agent's `NOTES`, or the
user's words.
With neither, stop and ask what to revise.
The story's status never changes.
A revision is not a review round.

## 1. Read and re-plan

Read the story, its plan (the `**Plan:**` line) and the defect.

- Revise only what the defect needs: the steps, the *Global Constraints* or
  *Review Focus*, the `## QA` entries.
- Keep every `AC<n>` label stable. A new criterion takes the next number.
- Every step you rewrite meets *Check what the plan prescribes* (`plan.md`).
- Every step you rewrite agrees with the acceptance criteria, and with the copy
  *Global Constraints* approves.

**A drift defect** comes from the plan drift check
(`~/.bir/kit/skills/bir-implement/plan-drift.md`): the commits that touched the
plan's paths since its `**Base:**`.

1. Read those commits.
2. Read every plan the `**Builds on:**` and `**Overlaps:**` lines name.
3. Re-plan each step they invalidate against the default branch as it is now:
   its files, signatures, copy and tests, and the *File Structure*.
4. The defect may name a blocker that merged off its plan, with its developer's
   `OFF_PLAN` entries. What the blocker built instead is the ground the steps
   now stand on.
5. Re-plan what changed: files, signatures, behaviour, approved copy. Leave what
   still holds as it is.

**Every revision sets `**Base:**`** to `origin/<repository.default_branch>` as
fetched in its worktree.
It does so even when drift left nothing else to change.
The plan is then confirmed, published and commented `Plan revised: <plan URL>`
with `base moved to <sha>, no step changed`.

## 2. A change to the acceptance criteria needs the user's approval first

The story body is the contract the code is reviewed and tested against.
A revision changes the criteria when it adds, drops or changes the meaning of an
`AC<n>`, or moves the `UI:` flag.

Before such a change, end with `OUTCOME: gate` and `GATE: question`, and edit
nothing.
List each change as `AC<n>: <was> → <becomes>`, one per line.

| The answer | Do |
|---|---|
| the user's yes | update the body (*1. Enrich*'s rules), and carry on |
| an `Unattended:` resume taking those changes | record each `AC<n>: <was> → <becomes>` as an assumed answer, update the body, and carry on |
| a no | edit nothing; remove the worktree as step 6 says; report `OUTCOME: done`, `PLAN: -`, `WORKTREE: -`, `NEXT: plan unchanged`, with the refused changes in `NOTES` |

After a no the defect stands, so the orchestrator stops the story.

A revision that only changes steps, constraints or scripts needs no approval.

A term the user settles during a revision goes in the story's `## Glossary`
section, as *1. Enrich* says.

## 3. A story in testing

A story in `tracker.statuses.in_testing` has merged code.
Revise only its `## QA` section, never an acceptance criterion or a step.
A defect elsewhere is a new story: report it.

## 4. A prototype delta

A revision that needs a screen or a state the approved prototype does not show
follows *2. Prototype* for that delta only.
It hands off, and carries on once the delta is approved.

- Pass the criteria gate (§2 above) before the handoff.
- A resume that changes the story goes through that gate too. Hand off again
  after it.
- Never change an approved prototype otherwise.

## 5. Write, publish and close the loop

Write the revised plan with `plan.md` and `qa.md`.
Its `## QA` stays one entry per `AC<n>`.

Publish it at its own path on the `bir` branch, where the story's `**Plan:**`
line points. It is one new commit: *4. Publish*'s records publish.
Include the story's `.bir/stories/<id>/prototype/` when the delta changed it.

Three older layouts:

| The story | Do |
|---|---|
| groomed before its prototype moved to `.bir/stories/<id>/prototype/` | its approved prototype is still in `docs/prototype/<component>/`; a delta starts the story's folder from it and publishes that folder, never the default branch |
| groomed when a PRD story's delta went to its PRD's `prototype/` | a delta starts the story's folder from the PRD's folder and publishes the story's folder, never the PRD's |
| its plan's link still names the retired design branch | move the plan at this first revision: read it there, write the revision at the path *Where a plan lives* gives, publish it, and point the story's `**Plan:**` and `**QA:**` lines at the new URL |

Then close the loop, as *5. Close the loop* does:

- Rebuild the `## QA` checklist as `qa.md` says: each item with its suffix
  rebuilt from the entry's `type`, and the box kept only where the `AC<n>`,
  title and type are unchanged.
- Correct the `blockedBy` links to what the plan now requires. But never remove
  a link to an open bug: the user added it on a failed check.
- Correct the `**Overlaps:**` lines to the soft overlaps the plan has now:
  add a new overlap, and remove one the plan no longer shares.
- Comment on the story: `Plan revised: <plan URL>`, and one line naming what
  changed.
- Set no status, and do not run `gh-board.sh set-status`.

## 6. Clean up

Remove the worktree and its branches as *4. Publish* says.

## Report

Report `OUTCOME: done`, `PLAN: <URL>`, `STATUS: <the story's unchanged status>`
and `WORKTREE: -`.
`NEXT:` is the step that was waiting:

| The story | `NEXT:` |
|---|---|
| a gated agent is waiting on the revision | `re-read the plan, then resume` |
| it is in `tracker.statuses.in_testing` | `your QA: the revised ## QA checklist` |
| not in testing, and no agent is waiting: a drift revise, or the user's own | `implement <id>` |

A stop that groom would make is a stop here too: a dirty worktree, a refused
publish.
