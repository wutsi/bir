# Prototype: a story (`UI: yes`)

This file says what a story's prototype starts from, where it lives and what is
recorded once it is approved.
It is followed in three places:

- *1. Read the input* of `SKILL.md`, for `bir-prototype <story-id>`;
- *2. Prototype* of `~/.bir/kit/skills/bir-groom/SKILL.md`, for a story whose
  `UI:` is `yes`;
- *Revise* of the analyst, for a delta the approved prototype does not show.

The analyst does not write the plan or move the story forward before the
prototype is approved.

## The PRD

Resolve the story's PRD exactly as *Where a plan lives* in
`~/.bir/kit/skills/bir-groom/SKILL.md` does:
its epic's `**PRD:**` link, or a QA bug's own `**PRD:**` line.
Then find that `PRD-NNN` as `~/.bir/kit/references/records.md` says.
That is on the `bir` branch, or under `docs/prd/` for a PRD written before the
move.
Read its `README.md` there.

- The PRD's `README.md` is the product input.
- Its `prototype/` folder is what its owner approved. A story never changes it.
- Take `UI:` as *1. Enrich* of that file says. A PRD's `UI: no` makes the
  story `no`. Under its `UI: yes`, the story is `yes` only when its slice
  reaches a §6 screen.
- A missing or ambiguous match is a question.

## Reuse, extend or build

Take the first row that applies:

| The story | Do |
|---|---|
| its `**Prototype:**` line names a prototype that is published where it points, and that shows every acceptance criterion | use it: it is already approved |
| its `**Prototype:**` line names a published prototype that misses a screen or a state | build that delta only |
| its PRD's index row is `ready`, its Prototype column set, and that prototype shows every acceptance criterion | use the PRD's prototype |
| its PRD has an approved prototype that misses a screen or a state | build that delta only |
| any other | build its prototype |

A prototype shows a criterion when the criterion maps to a page and a state in
it.
For a story with no criteria yet, map what the user said the screens must do,
and have the user confirm the mapping.

A reuse is a recorded check, not an omission. Map each criterion in the story:
`Prototype: PRD-001 offer-form (rental, sale, errors); delta: none`.

A delta extends the approved design.
Never redesign it, unless the user asked for that change in a direct run.

## The prototype directory

Every story's prototype lives in its own `.bir/stories/<id>/prototype/`, with or
without a PRD.
It is a record (`records.md`).
Why: publishing a folder replaces it whole. Two stories sharing one folder would
erase each other's work.

A reuse creates no folder.

Fetch the story's folder first with `record.py fetch`, when it is published.
When there is none, start it as a full copy of the first of these that applies:

| The story | Its baseline |
|---|---|
| its `**Prototype:**` line names another folder, from an earlier version of bir | that folder |
| builds on another story of the same PRD that has its own folder, merged or not | that story's `.bir/stories/<other-id>/prototype/`. With several, ask the user which one |
| has a PRD with an approved prototype | the PRD's `prototype/` |
| any other | the component's standing prototype, `docs/prototype/<component>/` |

- Bring a published baseline in with `record.py fetch`, then copy it.
- Copy the whole folder, so that its links work.
- Never publish the baseline again.
- A record already under `.bir/` in a reused worktree is the interrupted run's
  work. Keep it, and skip its fetch (`records.md`, *Writing*).

## The designer's brief

The `analyst` writes it, and hands off (`bir-groom`, *2. Prototype*).
Write it to `<worktree>/.bir/stories/<id>/brief.md`, beside the prototype
directory and never in it.
It is never published.

Before the handoff, copy the baseline into the prototype directory.

The brief contains:

- the story id, its title, the enriched story body and its acceptance criteria;
- the PRD's path, when there is one;
- the prototype directory, absolute, inside the grooming worktree;
- the baseline the directory started from;
- the absolute path of the grooming worktree. The prototype is created and
  edited there, never in the primary checkout;
- for a delta, the screens and states to add;
- the pages or modules affected, and the existing prototype pages and design
  tokens to follow;
- the states the acceptance criteria imply: default, empty, error, loading,
  denied, and a narrow or mobile viewport.

## After approval

- Add the prototype paths and a short "Prototype approved" note to the story, as
  a comment.
- Write the story body's `**Prototype:**` line:
  `**Prototype:** <paths>; delta: <what the delta adds>`. A later delta replaces
  it.
  - When the story has `**Plan:**` and `**QA:**` lines, it sits just above them.
    Otherwise it ends the body.
  - Read the body again just before you write it, and keep what changed since
    (`WRT-1`).
- A reuse writes it too: the reused path, and `delta: none`.
- The analyst makes the acceptance criteria match the approved prototype. Under
  `revise`, a criteria change goes through `revise.md`'s criteria gate (its §2)
  first.
- Change nothing in the PRD's folder or its index.
