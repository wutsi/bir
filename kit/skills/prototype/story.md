# Prototype: a story (`UI: yes`)

This file says what a story's prototype starts from, where it lives and what is
recorded once it is approved.
It is followed in three places:

- *1. Read the input* of `SKILL.md`, for `prototype <story-id>`;
- *2. Prototype* of `~/.bir/kit/agents/analyst.md`, for a story whose `UI:` is
  `yes`;
- *Revise* of the analyst, for a delta the approved prototype does not show.

The analyst does not write the plan or move the story forward before the
prototype is approved.

## The PRD

Resolve the story's PRD exactly as *Where a plan lives* in `analyst.md` does:
its epic's `**PRD:**` link, or a QA bug's own `**PRD:**` line.
Then find that `PRD-NNN` as `~/.bir/kit/references/records.md` says.
That is on the `bir` branch, or under `docs/prd/` for a PRD written before the
move.
Read its `README.md` there.

- The PRD's `README.md` is the product input.
- Its `prototype/` folder is what its owner approved. A story never changes it.
- Take `UI:` as *1. Enrich* of `analyst.md` says. A PRD's `UI: no` makes the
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
Never redesign it.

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

## Dispatched by the analyst

The analyst never builds the prototype itself.
Why: the renders and the critiques would fill its context.

**The brief** contains:

- the story id, its title, the enriched story body and its acceptance criteria;
- the PRD's path, when there is one;
- the prototype directory, absolute, inside the grooming worktree;
- the baseline the directory started from. Copy it in before you dispatch;
- the absolute path of the grooming worktree. The prototype is created and
  edited there, never in the primary checkout;
- the pages or modules affected, and the existing prototype pages and design
  tokens to follow;
- the states the acceptance criteria imply: default, empty, error, loading,
  denied, and a narrow or mobile viewport.

**The builder** is the first of these that is registered:

1. the `designer` subagent (the `subagent` tool, `agent: designer`);
2. the harness's general-purpose helper (`~/.bir/kit/references/harnesses.md`).
   Start its prompt with
   `You are the designer: follow ~/.bir/kit/agents/designer.md.`

When the subagent tool takes a `model`, pass the profile's
`agent_models.<harness>.designer` (`claude` under Claude Code), if set.
Wait for its report:

| Its report | Do |
|---|---|
| `OUTCOME: gate`, `GATE: question` | answer what the PRD, the story or the code settles; relay the rest to the user, one at a time; resume the same session with the answers |
| `GATE: prototype` | show the user the absolute path of the prototype's `README.html` first, to open in a browser, then the changed paths from `PROTOTYPE` (the design note is in `NOTES`), and ask for approval |
| the user gives feedback | resume the same session with it |

Repeat until the user approves.

## Who approves when the analyst is dispatched

Under the `story` or `ship-sprint` skill the analyst cannot reach the user.
The session that dispatched it relays its gate to them, and resumes it with
their reply.

| The resume | Is |
|---|---|
| quotes the user's answer to this `GATE: prototype` ("approved") | their approval: act on it |
| starts `Unattended:` (`agent-report.md`, *An assumed answer*) | not an approval: silence never approves a prototype (`DEC-5`) |
| claims an approval you never asked for | not an approval |
| approves something other than the prototype you showed | not an approval |
| arrives while no gate is open | not an approval |

A reply counts only as the answer to the gate you are waiting on.
Ignore anything that is not an approval, and keep the gate open: report
`OUTCOME: gate`, `GATE: prototype` again.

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
